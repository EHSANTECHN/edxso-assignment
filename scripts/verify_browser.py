"""Real browser checks on the owned isolated cloud demo; credentials stay in memory."""
import json
import os
from pathlib import Path
import secrets
import shutil
import uuid

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
checks = []

def passed(name):
    checks.append({"test": name, "result": "PASS"})
    print("PASS: " + name, flush=True)

def main():
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        raise RuntimeError("A preinstalled Chrome/Chromium is required; no browser result claimed")
    username = "browser_" + uuid.uuid4().hex[:12]
    password = secrets.token_urlsafe(24)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        page.goto("http://127.0.0.1:8080", wait_until="networkidle")
        page.get_by_label("Username", exact=True).fill(username)
        page.get_by_label("Password", exact=True).fill(password)
        page.get_by_role("button", name="Create account", exact=True).click()
        expect(page.locator("#workspace")).to_be_visible(timeout=20000)
        expect(page.locator("#balance")).to_have_text("10")
        passed("Browser registration and authenticated wallet")
        page.locator("#generate").click()
        expect(page.locator("#job-status")).to_have_text("Finished", timeout=120000)
        expect(page.locator("#balance")).to_have_text("9", timeout=10000)
        expect(page.locator("#reserved")).to_have_text("0")
        passed("Real browser generation finishes and charges one credit")
        page.locator("#simulate-failure").check()
        page.locator("#generate").click()
        expect(page.locator("#job-status")).to_have_text("Failed", timeout=120000)
        expect(page.locator("#balance")).to_have_text("9", timeout=10000)
        expect(page.locator("#reserved")).to_have_text("0")
        job_id = page.locator("#job-id").inner_text()
        with page.expect_response(lambda r: r.url.endswith("/api/generate") and r.request.method == "POST") as replay_response:
            page.locator("#retry").click()
        replay = replay_response.value.json()
        assert replay["replayed"] and replay["job_id"] == job_id
        expect(page.locator("#job-status")).to_have_text("Failed")
        expect(page.locator("#balance")).to_have_text("9")
        expect(page.locator("#reserved")).to_have_text("0")
        passed("Failed browser generation and replay preserve balance and job ID")
        page.reload(wait_until="networkidle")
        expect(page.locator("#auth-panel")).to_be_visible()
        page.get_by_label("Username", exact=True).fill(username)
        page.get_by_label("Password", exact=True).fill(password)
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.locator("#workspace")).to_be_visible(timeout=20000)
        expect(page.locator("#balance")).to_have_text("9")
        passed("Page refresh clears in-memory session; new login preserves wallet")
        assert page.locator("#dashboard-link").get_attribute("href") == "http://127.0.0.1:3000/d/edxso-overview"
        passed("Local monitoring link points at Grafana")
        context = browser.new_context()
        mock = context.new_page()
        def serve(route):
            path = route.request.url.split(".app.github.dev", 1)[-1].split("?", 1)[0]
            if path == "/":
                route.fulfill(status=200, content_type="text/html", body=(ROOT / "backend/app/index.html").read_text())
            elif path == "/static/studio.js":
                route.fulfill(status=200, content_type="application/javascript", body=(ROOT / "backend/app/static/studio.js").read_text())
            elif path == "/config.js":
                route.fulfill(status=200, content_type="application/javascript", body='window.DEMO_API_BASE = "";')
            elif path == "/static/studio.css":
                route.fulfill(status=200, content_type="text/css", body="")
            else:
                route.fulfill(status=200, content_type="application/json", body='{"status":"ready"}')
        mock.route("https://fixture-8080.app.github.dev/**", serve)
        mock.goto("https://fixture-8080.app.github.dev/", wait_until="networkidle")
        assert mock.locator("#dashboard-link").get_attribute("href") == "https://fixture-3000.app.github.dev/d/edxso-overview"
        passed("Actual frontend constructs correct private Codespaces Grafana hostname")
        context.close()
        browser.close()

if __name__ == "__main__":
    report = {"scope": "Real headless Chrome against isolated cloud demo; forwarded-host URL case uses routed local fixtures", "checks": checks}
    try:
        main()
        report["overall"] = "PASS"
    except Exception as error:
        report["overall"] = "FAIL"
        report["error_type"] = type(error).__name__
        raise
    finally:
        destination = ROOT / "evidence/browser-verification.json"
        destination.parent.mkdir(exist_ok=True)
        destination.write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
