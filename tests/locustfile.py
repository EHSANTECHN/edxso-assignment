"""One queued generation per authenticated fictional user; unfinished jobs are censored."""
import json
import os
from pathlib import Path
import time
import uuid
from locust import HttpUser, task, constant
from locust.exception import StopUser

fixtures = iter(json.loads(Path(os.environ["LOAD_FIXTURES_FILE"]).read_text()))

class GenerationUser(HttpUser):
    wait_time = constant(1)
    def on_start(self):
        self.fixture = next(fixtures)
        self.job_id = None
        self.accepted_at = None
    @task
    def journey(self):
        headers = {"Authorization": "Bearer " + self.fixture["token"]}
        if self.job_id is None:
            headers["Idempotency-Key"] = str(uuid.uuid4())
            with self.client.post("/api/generate", json={"simulate_failure": False}, headers=headers, name="/api/generate", catch_response=True) as response:
                if response.status_code != 202:
                    response.failure("Submission HTTP " + str(response.status_code))
                    raise StopUser()
                self.job_id = response.json()["job_id"]
                self.accepted_at = time.monotonic()
        else:
            with self.client.get("/api/jobs/" + self.job_id, headers=headers, name="/api/jobs/[id]", catch_response=True) as response:
                if response.status_code != 200:
                    response.failure("Polling HTTP " + str(response.status_code))
                    return
                status = response.json()["status"]
                if status in ("finished", "failed"):
                    self.environment.events.request.fire(request_type="JOB", name="Completed generation", response_time=(time.monotonic()-self.accepted_at)*1000, response_length=0, exception=None if status == "finished" else RuntimeError("Generation failed"), context={})
                    raise StopUser()
