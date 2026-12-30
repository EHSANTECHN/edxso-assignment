"""Check monitoring on an isolated cloud stack; never logs test credentials."""
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
checks = []

def http(base, path, data=None):
    req = urllib.request.Request(base + path, headers={"Content-Type": "application/json"}, data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            body = response.read().decode()
            return response.status, json.loads(body)
    except urllib.error.HTTPError as response:
        raise AssertionError("Monitoring endpoint returned HTTP " + str(response.code) + ": " + path.split("?")[0]) from None

def prom(expr):
    code, body = http("http://127.0.0.1:9090", "/api/v1/query?" + urllib.parse.urlencode({"query": expr}))
    assert code == 200 and body["status"] == "success", "Prometheus query failed"
    return body["data"]["result"]

def passed(name):
    checks.append({"test": name, "result": "PASS"})
    print("PASS: " + name, flush=True)

def main():
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            code, health = http("http://127.0.0.1:3000", "/api/health")
            if code == 200 and health.get("database") == "ok":
                break
        except (OSError, ValueError, AssertionError):
            pass
        time.sleep(2)
    else:
        raise AssertionError("Grafana HTTP/database readiness did not pass within 90 seconds")
    passed("Grafana health and database")
    code, datasource = http("http://127.0.0.1:3000", "/api/datasources/uid/prometheus")
    assert code == 200 and datasource["url"] == "http://prometheus:9090"
    passed("Grafana provisioned Prometheus datasource")
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        result = prom("edxso_frontend_journey_success")
        if result and float(result[0]["value"][1]) == 1:
            break
        time.sleep(5)
    else:
        raise AssertionError("Authenticated synthetic generation did not pass before deadline")
    passed("Authenticated generation synthetic from the configured monitoring mode")
    for metric in ("edxso_workers_up", "edxso_dispatcher_up", "edxso_database_up", "edxso_redis_up"):
        result = prom(metric)
        assert result and float(result[0]["value"][1]) >= 1, metric + " unavailable"
    passed("Worker, dispatcher, database and Redis metrics")
    code, body = http("http://127.0.0.1:3000", "/api/dashboards/uid/edxso-overview")
    assert code == 200
    dashboard = body["dashboard"]
    assert dashboard["uid"] == "edxso-overview"
    count = 0
    for panel in dashboard["panels"]:
        for target in panel.get("targets", []):
            expr = target.get("expr")
            if not expr:
                continue
            prom(expr)
            query = {"refId": "A", "datasource": {"type": "prometheus", "uid": "prometheus"}, "expr": expr, "instant": True, "range": False, "format": target.get("format", "time_series"), "intervalMs": 1000, "maxDataPoints": 100}
            now = int(time.time() * 1000)
            code, result = http("http://127.0.0.1:3000", "/api/ds/query", {"queries": [query], "from": str(now - 300000), "to": str(now)})
            assert code == 200 and "A" in result.get("results", {}), "Missing Grafana query result: " + panel["title"]
            answer = result["results"]["A"]
            assert not answer.get("error") and answer.get("status", 200) < 400, "Grafana query failed: " + panel["title"]
            count += 1
    assert count >= 13
    passed(str(count) + " dashboard queries through both Prometheus and Grafana")
    print("NOTE: this validates the isolated stack; it does not test the existing Codespaces port-forwarding session.")

if __name__ == "__main__":
    overall = "FAIL"
    try:
        main()
        overall = "PASS"
    finally:
        report = {"overall": overall, "scope": "Isolated GitHub Actions standard Linux runner; not the existing Codespace", "checks": checks}
        text = json.dumps(report, indent=2)
        print(text)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as stream:
                stream.write("## Monitoring verification\n\n```json\n" + text + "\n```\n")
