import json
import time
from datetime import datetime, timezone
from uuid import UUID

from rq import get_current_job

from app.credit_settlement import settle_job
from app.job_claims import claim_job


def log_event(event, job_id, **fields):
    print(
        json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "job_id": str(job_id),
            **fields,
        }),
        flush=True,
    )


# Keep the original demo function while we upgrade the API.
def simulate_generation():
    rq_job = get_current_job()
    job_id = rq_job.id if rq_job else None

    log_event("generation_started", job_id)

    time.sleep(30)

    log_event("generation_completed", job_id)

    return {
        "message": "Simulated video generation completed",
        "simulated": True,
    }


def process_generation(job_id: str):
    job = claim_job(UUID(job_id))

    if job is None:
        log_event("job_not_claimed", job_id)
        return {"status": "not_claimed"}

    log_event(
        "generation_started",
        job_id,
        attempt=job["attempts"],
    )

    time.sleep(30)

    succeeded = not job["simulate_failure"]

    result = {
        "message": "Simulated video generation completed",
        "simulated": True,
    }

    settled = settle_job(
        job_id=job["id"],
        lease_token=job["lease_token"],
        succeeded=succeeded,
        result=result if succeeded else None,
        error_code=None if succeeded else "SIMULATED_FAILURE",
    )

    if not settled:
        log_event("stale_attempt_ignored", job_id)
        return {"status": "not_settled"}

    status = "finished" if succeeded else "failed"

    log_event(
        "generation_settled",
        job_id,
        status=status,
        credit_action="charged" if succeeded else "released",
    )

    return {
        "job_id": str(job["id"]),
        "status": status,
    }