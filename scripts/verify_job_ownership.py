"""Read-only authorization assertions using two new fictional test accounts.
One 30-second job is submitted for the test owner; existing users are untouched.
Run on the API container: Get-Content scripts/verify_job_ownership.py -Raw | docker compose exec -T api python -
"""
import json
import secrets
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

BASE = "http://127.0.0.1:8000"

def call(method, path, data=None, token=None, key=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if key:
        headers["Idempotency-Key"] = key
    request = urllib.request.Request(
        BASE + path, method=method, headers=headers,
        data=json.dumps(data).encode() if data is not None else None,
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, None if response.status == 204 else json.load(response)
    except urllib.error.HTTPError as response:
        return response.code, json.load(response)

def account():
    credentials = {
        "username": "ownership_" + uuid.uuid4().hex[:12],
        "password": secrets.token_urlsafe(24),
    }
    code, user = call("POST", "/api/auth/register", credentials)
    assert code == 201, f"Registration returned {code}"
    code, session = call("POST", "/api/auth/login", credentials)
    assert code == 200, f"Login returned {code}"
    return user, session["access_token"]

def main():
    owner, owner_token = account()
    other, other_token = account()
    code, job = call("POST", "/api/generate", {"simulate_failure": False}, owner_token, str(uuid.uuid4()))
    assert code == 202, f"Generation returned {code}"
    path = "/api/jobs/" + job["job_id"]
    checks = []
    for name, token, expected in [
        ("Owner can read the job", owner_token, 200),
        ("Other user cannot read the job", other_token, 404),
        ("Anonymous caller cannot read the job", None, 401),
    ]:
        code, _ = call("GET", path, token=token)
        assert code == expected, f"{name}: expected {expected}, got {code}"
        checks.append({"test": name, "status": code, "result": "PASS"})
    code, other_wallet = call("GET", "/api/auth/me", token=other_token)
    assert code == 200 and other_wallet["balance"] == 10 and other_wallet["reserved_credits"] == 0
    checks.append({"test": "Other user's credits unchanged", "result": "PASS"})
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "overall": "PASS",
              "scope": "Owned local demo; new synthetic accounts; tokens/passwords never printed",
              "fixture_job_id": job["job_id"], "checks": checks}
    print(json.dumps(report, indent=2))
    for token in (owner_token, other_token):
        call("POST", "/api/auth/logout", token=token)

if __name__ == "__main__":
    main()
