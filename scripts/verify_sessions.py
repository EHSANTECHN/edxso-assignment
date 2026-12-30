"""Check sessions and database permissions without printing credentials."""
import json
import secrets
import uuid
from datetime import datetime, timezone
from verify_core import ROOT, account, request, sql, dc

checks = []
def passed(name):
    checks.append({'test': name, 'result': 'PASS'})
    print('PASS:', name, flush=True)

user, token = account('session')
assert request('GET', '/api/auth/me', token='x' * 43)[0] == 401
passed('Random fabricated session token rejected')
assert sql("SELECT (password_hash LIKE '$argon2id$%')::text FROM users WHERE id='" + user['user_id'] + "'") == 'true'
passed('Stored password uses Argon2id; password value not printed')
sql("UPDATE sessions SET expires_at=created_at+interval '1 microsecond' WHERE user_id='" + user['user_id'] + "'")
assert request('GET', '/api/auth/me', token=token)[0] == 401
passed('Expired session rejected; expiry accelerated only for synthetic account')
new_user, new_token = account('revoke')
sql("DELETE FROM sessions WHERE user_id='" + new_user['user_id'] + "'")
assert request('GET', '/api/auth/me', token=new_token)[0] == 401
passed('Revoked session rejected')
probe = '''from psycopg.errors import InsufficientPrivilege
from app.database import get_connection
try:
    with get_connection() as c:
        c.execute("CREATE TABLE public.forbidden_permission_probe (id integer)")
        raise AssertionError("Application unexpectedly allowed CREATE TABLE")
except InsufficientPrivilege:
    print("CREATE TABLE denied as expected")
'''
assert 'denied as expected' in dc('exec', '-T', 'api', 'python', '-c', probe)
passed('Application role cannot create public tables')
assert sql("SELECT has_table_privilege('edxso_app','credit_events','UPDATE')::text||','||has_table_privilege('edxso_app','credit_events','DELETE')::text") == 'false,false'
passed('Application role cannot update or delete credit audit events')
(ROOT/'evidence'/'session-verification.json').write_text(json.dumps({'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'overall':'PASS','checks':checks}, indent=2), encoding='utf-8')