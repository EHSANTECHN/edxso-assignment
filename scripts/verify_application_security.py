"""Owned-local-demo security checks. All credentials are synthetic and kept in memory."""
import concurrent.futures
import json
import re
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from verify_core import ROOT, account, dc, me, request, sql, submit, wait_job

checks = []
def passed(name, details):
    checks.append({"test": name, "result": "PASS", "details": details})
    print("PASS: " + name, flush=True)

def edge(method, path, token=None, data=None):
    headers = {"Content-Type": "application/json", "User-Agent": "edxso-owned-demo-security-check"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request("http://127.0.0.1:8080" + path, method=method, headers=headers, data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read().decode()
            try: body = json.loads(raw)
            except ValueError: body = raw
            return response.status, body
    except urllib.error.HTTPError as response:
        return response.code, None

def scrape(token):
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(lambda _: edge("GET", "/api/demo-content", token)[0], range(60)))
    return {str(code): codes.count(code) for code in sorted(set(codes))}

def main():
    owner, owner_token = account("securitya")
    other, other_token = account("securityb")
    assert me(owner_token)["role"] == "user"
    invalid = {"username": "forbidden_" + uuid.uuid4().hex[:8], "password": uuid.uuid4().hex, "role": "admin"}
    assert request("POST", "/api/auth/register", invalid)[0] == 422
    assert edge("GET", "/api/admin/summary", owner_token)[0] == 403
    assert edge("GET", "/api/admin/summary")[0] == 401
    try:
        sql("UPDATE users SET role='admin' WHERE id='" + owner["user_id"] + "'")
        assert edge("GET", "/api/admin/summary", owner_token)[0] == 200
    finally:
        sql("UPDATE users SET role='user' WHERE id='" + owner["user_id"] + "'")
    passed("Role checks and privilege-injection rejection", "Client role injection: 422; ordinary user admin request: 403; anonymous: 401; controlled synthetic admin: 200; role restored.")

    rls_code = """import os,json
from uuid import UUID,uuid4
from psycopg.errors import InsufficientPrivilege
from app.database import get_connection
a=UUID(os.environ['TEST_A']);b=UUID(os.environ['TEST_B'])
for current,other in [(a,b),(b,a)]:
 with get_connection(current) as c:
  assert [r['user_id'] for r in c.execute('SELECT user_id FROM wallets').fetchall()]==[current]
  assert c.execute('SELECT user_id FROM wallets WHERE user_id=%s',(other,)).fetchall()==[]
with get_connection() as c:
 assert c.execute('SELECT id FROM generation_jobs').fetchall()==[]
 assert c.execute('SELECT user_id FROM wallets').fetchall()==[]
try:
 with get_connection(a) as c:
  c.execute('INSERT INTO generation_jobs(user_id,idempotency_key) VALUES(%s,%s)',(b,uuid4()))
  raise AssertionError('Cross-user insert unexpectedly succeeded')
except InsufficientPrivilege:pass
try:
 with get_connection(a) as c:
  c.execute('UPDATE wallets SET balance=balance-1 WHERE user_id=%s',(a,))
  raise AssertionError('API role unexpectedly allowed direct balance deduction')
except InsufficientPrivilege:pass
print(json.dumps({'wallet_isolation':'PASS','missing_context':'PASS','cross_user_insert':'PASS','direct_api_debit':'DENIED'}))
"""
    rls_result = json.loads(dc("exec", "-T", "-e", "TEST_A=" + owner["user_id"], "-e", "TEST_B=" + other["user_id"], "api", "python", "-c", rls_code))
    passed("RLS and least-privilege transaction boundaries", rls_result)
    baseline = sql("BEGIN; ALTER TABLE wallets DISABLE ROW LEVEL SECURITY; SET LOCAL ROLE edxso_app; SELECT 'CONTROLLED_BASELINE_VISIBLE='||count(*) FROM wallets; RESET ROLE; ROLLBACK;")
    assert "CONTROLLED_BASELINE_VISIBLE=" in baseline
    assert sql("SELECT relrowsecurity::text FROM pg_class WHERE relname='wallets'") == "true"
    passed("Before/after RLS evidence with rollback", {"baseline": baseline, "after": "Application context sees one wallet; no context sees none.", "method": "RLS disabled only inside the administrator transaction; transaction rolled back immediately. No persisted policy or data change."})

    code, job, _ = submit(owner_token)
    assert code == 202
    job_id = job["job_id"]
    assert request("GET", "/api/jobs/" + job_id, token=owner_token)[0] == 200
    assert request("GET", "/api/jobs/" + job_id, token=other_token)[0] == 404
    assert request("GET", "/api/jobs/" + job_id)[0] == 401
    assert wait_job(owner_token, job_id)["status"] == "finished"
    path = "/api/jobs/" + job_id + "/artifact"
    assert edge("GET", path, owner_token)[0] == 200
    assert edge("GET", path, other_token)[0] == 404
    assert edge("GET", path)[0] == 401
    passed("Job and downloadable artifact ownership", {"owner": 200, "other_user": 404, "anonymous": 401, "artifact": "Fictional JSON result; no public object storage."})

    configuration = ROOT / "infra/edge/nginx.conf"
    original = configuration.read_text()
    try:
        configuration.write_text(original.replace(" server {", " limit_req_dry_run on;\n server {", 1), encoding="utf-8", newline="\n")
        dc("exec", "-T", "edge", "nginx", "-t")
        dc("exec", "-T", "edge", "nginx", "-s", "reload")
        time.sleep(2)
        before = scrape(owner_token)
    finally:
        configuration.write_text(original, encoding="utf-8", newline="\n")
        dc("exec", "-T", "edge", "nginx", "-t")
        dc("exec", "-T", "edge", "nginx", "-s", "reload")
    time.sleep(15)
    after = scrape(owner_token)
    assert before.get("200", 0) == 60, before
    assert after.get("429", 0) > 0, after
    passed("Controlled scraping before/after rate enforcement", {"requests_each": 60, "concurrency": 10, "before_dry_run": before, "after_enforced": after, "configuration_restored": True})

    for path in ["/.env", "/.git/config", "/backend/app/jobs.py", "/metrics"]:
        assert edge("GET", path)[0] == 404, path
    assert edge("DELETE", "/api/generate")[0] == 405
    assert edge("POST", "/api/auth/register", data={"padding": "x" * 20000})[0] == 413
    _, frontend = edge("GET", "/static/studio.js")
    assert isinstance(frontend, str)
    assert not any(value in frontend for value in ["DB_PASSWORD_FILE", ".secrets/", "auth_start_session", "BEGIN PRIVATE KEY"])
    passed("Edge restrictions and frontend exposure review", "Private/source paths: 404; forbidden method: 405; oversized request: 413; no backend secret references in the served bundle. Same-origin API config is public, not a secret.")

    notification_since = datetime.now(timezone.utc)
    for _ in range(20):
        assert request("GET", "/api/auth/me")[0] == 401
    deadline = time.monotonic() + 90
    firing = None
    while time.monotonic() < deadline:
        with urllib.request.urlopen("http://127.0.0.1:9090/api/v1/alerts", timeout=10) as response:
            alerts = json.load(response)["data"]["alerts"]
        firing = next((a for a in alerts if a["labels"].get("alertname") == "RepeatedAuthorizationFailures" and a["state"] == "firing"), None)
        if firing: break
        time.sleep(3)
    assert firing is not None, "Configured security alert did not fire during the observation window"
    (ROOT / "evidence/security-alert-firing.json").write_text(json.dumps(firing, indent=2), encoding="utf-8")
    delivery_deadline = time.monotonic() + 30
    notifications = ""
    while time.monotonic() < delivery_deadline:
        notifications = dc("exec", "-T", "redis", "redis-cli", "--raw", "LRANGE", "edxso:alert_notifications", "0", "30")
        records = [json.loads(line) for line in notifications.splitlines() if line.strip().startswith("{")]
        if any(item.get("alert") == "RepeatedAuthorizationFailures" and item.get("status") == "firing" and datetime.fromisoformat(item["time"]) >= notification_since for item in records):
            break
        time.sleep(2)
    else:
        raise AssertionError("Security alert fired but local webhook delivery was not observed")
    (ROOT / "evidence/local-alert-notifications.txt").write_text(notifications, encoding="utf-8")
    passed("Repeated authorization failures trigger a security alert", {"state": "firing", "alert": "RepeatedAuthorizationFailures", "delivery": "Local Alertmanager webhook receiver; no external messages sent."})
    for token in [owner_token, other_token]:
        assert request("POST", "/api/auth/logout", token=token)[0] == 204

if __name__ == "__main__":
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "scope": "Owned local demo, synthetic accounts only", "checks": checks}
    try:
        main()
        report["overall"] = "PASS"
    except Exception as error:
        report["overall"] = "FAIL"
        report["error"] = str(error)
        raise
    finally:
        (ROOT / "evidence/application-security-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
