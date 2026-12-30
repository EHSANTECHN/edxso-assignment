"""Measure real-browser frontend failure detection and recovery in an isolated CI stack."""
import json
import os
import time
from datetime import datetime, timezone
from verify_core import ROOT, dc
from verify_monitoring import prom, http

def wait_for(predicate, seconds, message):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(2)
    raise AssertionError(message)

def metric(name):
    result = prom(name)
    return float(result[0]["value"][1]) if result else None

def notification(status, since):
    raw = dc("exec", "-T", "redis", "redis-cli", "--raw", "LRANGE", "edxso:alert_notifications", "0", "40")
    return any(item.get("alert") == "FrontendJourneyFailed" and item.get("status") == status and datetime.fromisoformat(item["time"]).timestamp() >= since for item in (json.loads(line) for line in raw.splitlines() if line.startswith("{")))

def restore():
    dc("up", "-d", "--no-deps", "--no-build", "--wait", "--wait-timeout", "90", "api")
    dc("exec", "-T", "edge", "nginx", "-s", "reload")

def firing():
    _, response = http("http://127.0.0.1:9090", "/api/v1/alerts")
    return any(a["labels"].get("alertname") == "FrontendJourneyFailed" and a["state"] == "firing" for a in response["data"]["alerts"])

def main():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("Incident mutation is limited to an isolated GitHub Actions test stack")
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "scope": "Isolated cloud CI stack with continuous real Chromium UI probe", "overall": "FAIL"}
    destination = ROOT / "evidence/browser-incident-verification.json"
    try:
        wait_for(lambda: metric("edxso_frontend_journey_success") == 1, 180, "Browser baseline did not pass")
        wait_for(lambda: not firing(), 30, "Startup frontend alert did not resolve before the drill")
        # Clear only the isolated receiver's bounded audit buffer before the drill.
        dc("exec", "-T", "redis", "redis-cli", "DEL", "edxso:alert_notifications")
        started = time.monotonic()
        fault_epoch = time.time()
        dc("-f", str(ROOT / "compose.yaml"), "-f", str(ROOT / "compose.browser.yaml"), "-f", str(ROOT / "compose.incident.yaml"), "up", "-d", "--no-deps", "--no-build", "--wait", "--wait-timeout", "90", "api")
        dc("exec", "-T", "edge", "nginx", "-s", "reload")
        wait_for(firing, max(1, 295 - (time.monotonic()-started)), "Frontend alert did not fire within five minutes")
        report["deployment_to_firing_seconds"] = round(time.monotonic()-started, 2)
        assert report["deployment_to_firing_seconds"] < 300
        raw = dc("exec", "-T", "redis", "redis-cli", "--raw", "GET", "edxso:browser_probe:state")
        state = json.loads(raw)
        assert state["updated"] >= fault_epoch and state["success"] == 0 and state["config"] == 0
        report["failure_observed_by"] = "Real browser UI attempt with the served localhost API base"
        wait_for(lambda: notification("firing", fault_epoch), 30, "Local firing webhook delivery missing")
        report["local_firing_notification"] = True
        recovery_started = time.monotonic()
        recovery_epoch = time.time()
        restore()
        wait_for(lambda: metric("edxso_frontend_journey_success") == 1 and metric("edxso_frontend_config_valid") == 1, 200, "Browser journey did not recover")
        wait_for(lambda: not firing(), 30, "Frontend alert did not resolve")
        wait_for(lambda: notification("resolved", recovery_epoch), 40, "Local resolved webhook delivery missing")
        report["restoration_to_recovered_seconds"] = round(time.monotonic()-recovery_started, 2)
        report["local_resolved_notification"] = True
        report["overall"] = "PASS"
    finally:
        restore()
        destination.parent.mkdir(exist_ok=True)
        destination.write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
    assert report["overall"] == "PASS"

if __name__ == "__main__":
    main()
