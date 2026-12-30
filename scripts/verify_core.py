"""End-to-end checks against this local fictional demo; never prints tokens/passwords."""
import concurrent.futures
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DOCKER = os.environ.get('DOCKER_EXE', r'D:\DevOpsTools\Docker\resources\bin\docker.exe')
BASE = os.environ.get('TEST_BASE_URL', 'http://127.0.0.1:8000')
RESULTS = []

def dc(*args):
    p = subprocess.run([DOCKER, 'compose', '--project-directory', str(ROOT), *args], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('Docker command failed: ' + ' '.join(args[:3]) + '\n' + p.stderr[-1500:])
    return p.stdout

def sql(statement):
    return dc('exec', '-T', 'db', 'psql', '-U', 'postgres', '-d', 'edxso', '-v', 'ON_ERROR_STOP=1', '-At', '-c', statement).strip()

def request(method, path, data=None, token=None, key=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if key:
        headers['Idempotency-Key'] = key
    body = json.dumps(data).encode() if data is not None else None
    start = time.perf_counter()
    req = urllib.request.Request(BASE + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            return response.status, (None if response.status == 204 else json.load(response)), (time.perf_counter()-start)*1000
    except urllib.error.HTTPError as response:
        return response.code, json.load(response), (time.perf_counter()-start)*1000

def account(suffix):
    username = 'verify_' + uuid.uuid4().hex[:10] + suffix
    password = secrets.token_urlsafe(24)
    code, user, _ = request('POST', '/api/auth/register', {'username': username, 'password': password})
    assert code == 201, (code, user)
    code, login, _ = request('POST', '/api/auth/login', {'username': username, 'password': password})
    assert code == 200, code
    return user, login['access_token']

def check(name, details):
    RESULTS.append({'test': name, 'result': 'PASS', 'details': details})
    print('PASS:', name, flush=True)

def me(token):
    code, result, _ = request('GET', '/api/auth/me', token=token)
    assert code == 200
    return result

def submit(token, key=None, fail=False):
    return request('POST', '/api/generate', {'simulate_failure': fail}, token, key or str(uuid.uuid4()))

def wait_job(token, job_id, timeout=110):
    limit = time.monotonic() + timeout
    while time.monotonic() < limit:
        code, result, _ = request('GET', '/api/jobs/' + job_id, token=token)
        assert code == 200, code
        if result['status'] in ('finished', 'failed'):
            return result
        time.sleep(2)
    raise AssertionError('Timed out waiting for synthetic job ' + job_id)

def main():
    a, token_a = account('a')
    b, token_b = account('b')
    assert request('GET', '/api/auth/me')[0] == 401
    assert request('POST', '/api/generate', {'simulate_failure': False}, key=str(uuid.uuid4()))[0] == 401
    assert me(token_a)['balance'] == 10
    check('Anonymous access rejected', 'Both /me and /generate returned 401; new synthetic wallet starts at 10.')

    key = str(uuid.uuid4())
    code, job, latency = submit(token_a, key)
    assert code == 202, (code, job)
    job_id = job['job_id']
    wallet = me(token_a)
    assert (wallet['balance'], wallet['reserved_credits']) == (10, 1), wallet
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        duplicates = list(pool.map(lambda _: submit(token_a, key), range(8)))
    assert all(x[0] == 202 and x[1]['job_id'] == job_id and x[1]['replayed'] for x in duplicates)
    assert submit(token_a, key, True)[0] == 409
    assert request('GET', '/api/jobs/' + job_id, token=token_b)[0] == 404
    check('Reservation, concurrent idempotency and ownership', {'acceptance_ms': round(latency, 2), 'duplicates': 8, 'wallet_during_run': wallet, 'other_user_status': 404})
    finished = wait_job(token_a, job_id)
    assert finished['status'] == 'finished', finished
    wallet = me(token_a)
    assert (wallet['balance'], wallet['reserved_credits']) == (9, 0), wallet
    assert sql("SELECT string_agg(kind || ':' || n, ',' ORDER BY kind) FROM (SELECT kind, count(*) n FROM credit_events WHERE job_id='" + job_id + "' GROUP BY kind) t") == 'charged:1,reserved:1'
    dc('exec', '-T', 'worker', 'python', '-c', 'from app.jobs import process_generation; process_generation(' + repr(job_id) + ')')
    assert me(token_a)['balance'] == 9
    check('Success charges exactly once; duplicate worker delivery ignored', {'job_id': job_id, 'wallet_after': wallet})

    code, failed_job, _ = submit(token_a, fail=True)
    assert code == 202
    failed = wait_job(token_a, failed_job['job_id'])
    assert failed['status'] == 'failed' and failed['error_code'] == 'SIMULATED_FAILURE', failed
    wallet = me(token_a)
    assert (wallet['balance'], wallet['reserved_credits']) == (9, 0), wallet
    check('Generation failure releases reservation without charge', {'job': failed, 'wallet_after': wallet})

    try:
        dc('stop', 'redis')
        code, delayed, _ = submit(token_a)
        assert code == 202, (code, delayed)
        assert me(token_a)['reserved_credits'] == 1
        check('Redis outage preserves durable accepted job', '202 returned while Redis was stopped; PostgreSQL reservation recorded.')
    finally:
        dc('start', 'redis')
    assert wait_job(token_a, delayed['job_id'])['status'] == 'finished'
    assert me(token_a)['balance'] == 8
    check('Queue delivery recovers after Redis restart', 'The same accepted job finished and charged one credit.')

    code, crash, _ = submit(token_a)
    assert code == 202
    # A 30-second probe may already occupy the single worker.
    for _ in range(90):
        state = request('GET', '/api/jobs/' + crash['job_id'], token=token_a)[1]
        if state['status'] == 'running':
            break
        time.sleep(1)
    assert state['status'] == 'running', 'Fault fixture was not running: ' + str(state)
    try:
        dc('kill', '-s', 'SIGKILL', 'worker')
        sql("UPDATE generation_jobs SET lease_expires_at=now()-interval '1 second' WHERE id='" + crash['job_id'] + "' AND user_id='" + a['user_id'] + "'")
    finally:
        dc('up', '-d', 'worker')
    retried = wait_job(token_a, crash['job_id'])
    assert retried['status'] == 'finished' and retried['attempts'] == 2, retried
    assert me(token_a)['balance'] == 7
    check('Killed worker recovered without double charge', {'job': retried, 'method': 'Killed worker during 30-second sleep; advanced only this synthetic job lease to the past to exercise recovery without a two-minute wait.'})

    c, token_c = account('c')
    try:
        dc('stop', 'dispatcher', 'worker')
        sql("UPDATE wallets SET balance=2 WHERE user_id='" + c['user_id'] + "'")
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(pool.map(lambda _: submit(token_c), range(10)))
        codes = [r[0] for r in responses]
        assert codes.count(202) == 2 and codes.count(402) == 8, codes
        assert me(token_c)['reserved_credits'] == 2
        sql("UPDATE generation_jobs SET created_at=now()-interval '31 minutes' WHERE user_id='" + c['user_id'] + "'")
        dc('run', '--rm', '--no-deps', 'dispatcher', 'python', '-c', 'from app.reconciliation import reconcile_jobs; reconcile_jobs()')
        wallet = me(token_c)
        assert (wallet['balance'], wallet['reserved_credits']) == (2, 0), wallet
        check('Concurrent requests cannot overspend; abandoned reservations released', {'accepted': 2, 'insufficient_credit': 8, 'wallet_after': wallet, 'method': 'Paused dispatcher/worker; set only this synthetic account balance to two; advanced its queued job timestamps to test expiry.'})
    finally:
        dc('up', '-d', 'worker', 'dispatcher')
    assert sql("SELECT rolsuper::text||','||rolcreatedb::text||','||rolcreaterole::text FROM pg_roles WHERE rolname='edxso_app'") == 'false,false,false'
    check('Application database role is not privileged', 'NOSUPERUSER, NOCREATEDB, NOCREATEROLE verified in PostgreSQL.')

if __name__ == '__main__':
    report = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'environment': os.environ.get('TEST_ENVIRONMENT', 'Owned local Docker demo; real 30-second worker simulation; synthetic accounts only.'), 'checks': RESULTS}
    try:
        main()
        report['overall'] = 'PASS'
    except Exception as error:
        report['overall'] = 'FAIL'
        report['error'] = str(error)
        raise
    finally:
        destination = ROOT / 'evidence' / 'core-verification.json'
        destination.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print('Report:', destination, flush=True)