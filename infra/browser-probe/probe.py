"""Continuous real-browser probe of this owned demo; no external browser endpoint."""
import json
import os
import secrets
import time
import uuid
import redis
from playwright.sync_api import sync_playwright, expect

connection = redis.Redis.from_url(os.environ["REDIS_URL"], socket_connect_timeout=2, socket_timeout=2)
base = os.environ.get("SYNTHETIC_BASE_URL", "http://edge:8080")
key = "edxso:browser_probe:state"
state = {"success": 0, "config": 0, "updated": time.time(), "maintenance": 0, "duration": 0}

def save():
    connection.set(key, json.dumps(state), ex=300)

def main():
    with sync_playwright() as playwright:
        # Only the owned demo is visited. No debugging/browser-control port is exposed.
        browser = playwright.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        while True:
            start = time.monotonic()
            context = None
            phase = "connect"
            try:
                if connection.exists("edxso:probe:paused"):
                    state["maintenance"] = 1
                    save()
                    time.sleep(5)
                    continue
                state["maintenance"] = 0
                username = "synthetic_web_" + uuid.uuid4().hex[:12]
                password = secrets.token_urlsafe(24)
                context = browser.new_context()
                page = context.new_page()
                page.goto(base, wait_until="networkidle", timeout=15000)
                state["config"] = int(page.evaluate("window.DEMO_API_BASE === ''"))
                page.get_by_label("Username", exact=True).fill(username)
                page.get_by_label("Password", exact=True).fill(password)
                phase = "registration"
                page.get_by_role("button", name="Create account", exact=True).click()
                expect(page.locator("#workspace")).to_be_visible(timeout=15000)
                expect(page.locator("#account-name")).to_have_text(username)
                expect(page.locator("#balance")).to_have_text("10")
                phase = "generation"
                page.locator("#generate").click()
                expect(page.locator("#job-status")).to_have_text("Finished", timeout=95000)
                phase = "settlement"
                expect(page.locator("#balance")).to_have_text("9", timeout=10000)
                expect(page.locator("#reserved")).to_have_text("0")
                state["success"] = 1
                state.pop("error_type", None)
            except Exception as error:
                state["success"] = 0
                state["error_type"] = type(error).__name__
                state["failed_phase"] = phase
                print(json.dumps({"event": "browser_probe_failed", "error_type": type(error).__name__, "phase": phase}), flush=True)
            finally:
                if context is not None:
                    context.close()
            state["updated"] = time.time()
            state["duration"] = time.monotonic() - start
            try:
                save()
            except redis.RedisError:
                print(json.dumps({"event": "browser_probe_state_unavailable"}), flush=True)
            time.sleep(max(5, 60 - (time.monotonic() - start)))

if __name__ == "__main__":
    main()
