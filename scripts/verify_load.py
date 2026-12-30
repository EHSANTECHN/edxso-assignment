"""Bounded 50-user Locust comparison on an isolated cloud stack only."""
import csv
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from verify_core import ROOT, account, dc, sql

RUN_SECONDS = 45
USER_COUNT = 50
WORK = ROOT / "work"
REPORT = ROOT / "evidence/load-comparison.json"

def fixture_condition(fixtures):
    return ",".join("'" + str(uuid.UUID(item["user_id"])) + "'" for item in fixtures)

def snapshot(fixtures):
    condition = fixture_condition(fixtures)
    return json.loads(sql("SELECT json_build_object('accepted',count(*),'finished',count(*) FILTER (WHERE status='finished'),'failed',count(*) FILTER (WHERE status='failed'),'queued',count(*) FILTER (WHERE status='queued'),'running',count(*) FILTER (WHERE status='running')) FROM generation_jobs WHERE user_id IN (" + condition + ")"))

def cleanup(fixtures):
    dc("stop", "--timeout", "35", "worker", "dispatcher")
    condition = fixture_condition(fixtures)
    sql("UPDATE generation_jobs SET created_at=now()-interval '31 minutes',lease_expires_at=now()-interval '1 second' WHERE user_id IN (" + condition + ") AND status IN ('queued','running')")
    dc("run", "--rm", "--no-deps", "dispatcher", "python", "-c", "from app.reconciliation import reconcile_jobs; reconcile_jobs()")

def number(row, key, fallback=None):
    value = row.get(key, row.get(fallback, "") if fallback else "")
    return float(value) if value else None

def trial(name, workers):
    fixtures = []
    try:
        for _ in range(USER_COUNT):
            user, token = account("load" + name)
            fixtures.append({"user_id": user["user_id"], "token": token})
        path = WORK / ("load-" + name + ".json")
        path.write_text(json.dumps(fixtures))
        path.chmod(0o600)
        dc("up", "-d", "--no-deps", "--no-build", "--scale", "worker=" + str(workers), "worker", "dispatcher")
        env = os.environ.copy()
        env["LOAD_FIXTURES_FILE"] = str(path)
        prefix = WORK / ("locust-" + name)
        result = subprocess.run([sys.executable, "-m", "locust", "-f", str(ROOT / "tests/locustfile.py"), "--headless", "--host", "http://127.0.0.1:8080", "-u", str(USER_COUNT), "-r", "50", "-t", str(RUN_SECONDS) + "s", "--stop-timeout", "2", "--csv", str(prefix), "--csv-full-history", "--only-summary"], env=env, timeout=90)
        observed = snapshot(fixtures)
        with Path(str(prefix) + "_stats.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        http = [{"method": row["Type"], "endpoint": row["Name"], "requests": int(row["Request Count"]), "failures": int(row["Failure Count"]), "p50_ms": number(row, "50%", "Median Response Time"), "p95_ms": number(row, "95%"), "requests_per_second": number(row, "Requests/s")} for row in rows if row["Type"] in ("GET", "POST")]
        completion = [{"completed_samples": int(row["Request Count"]), "p50_ms": number(row, "50%", "Median Response Time"), "p95_ms": number(row, "95%")} for row in rows if row["Type"] == "JOB"]
        with Path(str(prefix) + "_stats_history.csv").open() as stream:
            history = list(csv.DictReader(stream))
        peak = max((int(float(row.get("User Count", 0))) for row in history), default=0)
        report = {"label": name, "workers": workers, "configured_users": USER_COUNT, "observed_peak_users": peak, "observation_seconds": RUN_SECONDS, "job_states_at_window_end": observed, "http": http, "completion_latency_finished_jobs_only": completion, "locust_exit_code": result.returncode}
        assert result.returncode == 0, "Locust reported request failures"
        assert peak == USER_COUNT, "50 concurrent users were not observed"
        assert observed["accepted"] == USER_COUNT, "Not all users submitted exactly one job"
        assert sum(item["failures"] for item in http) == 0
        print("PASS: load trial " + name + "; observed peak " + str(peak), flush=True)
        return report
    finally:
        if fixtures:
            cleanup(fixtures)
        dc("up", "-d", "--no-build", "worker", "dispatcher")

def main():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("This disruptive load comparison is limited to an isolated GitHub Actions stack")
    WORK.mkdir(exist_ok=True)
    REPORT.parent.mkdir(exist_ok=True)
    report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "scope": "Isolated GitHub Actions Linux runner, fictional accounts, HTTP gateway", "method": "One 45-second observation with 50 concurrent users per configuration; one job per user. Login/registration occur before measurement. Unfinished jobs are censored, then their fixture reservations are released by accelerated reconciliation. No production data or user database is touched.", "trials": [], "overall": "FAIL"}
    report["environment"] = {"platform": platform.platform(), "python": sys.version.split()[0], "logical_cpus": os.cpu_count(), "physical_memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"), "runner_os": os.environ.get("RUNNER_OS"), "runner_arch": os.environ.get("RUNNER_ARCH"), "runner_image": os.environ.get("ImageOS"), "runner_image_version": os.environ.get("ImageVersion"), "docker_version": subprocess.check_output([os.environ.get("DOCKER_EXE","docker"),"version","--format","{{.Server.Version}}"],text=True).strip()}
    dc("exec", "-T", "redis", "redis-cli", "SET", "edxso:probe:paused", "1", "EX", "900")
    try:
        deadline = time.monotonic() + 100
        while int(sql("SELECT count(*) FROM generation_jobs WHERE status IN ('queued','running')")):
            if time.monotonic() > deadline:
                raise AssertionError("Prior synthetic jobs did not drain")
            time.sleep(2)
        report["trials"].append(trial("baseline", 1))
        report["trials"].append(trial("scaled", 3))
        report["overall"] = "PASS"
        report["interpretation_limit"] = "Single short runs establish observed behavior only. Completed-job latency excludes jobs unfinished at the deadline; this is not a sustained capacity or production SLO estimate. Scaling workers changes capacity, not the simulated 30-second service time."
    finally:
        dc("up", "-d", "--no-deps", "--no-build", "--scale", "worker=1", "worker", "dispatcher")
        dc("exec", "-T", "redis", "redis-cli", "DEL", "edxso:probe:paused")
        REPORT.write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
    assert report["overall"] == "PASS"

if __name__ == "__main__":
    main()
