from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictBool

from app.database import get_connection
from app.dependencies import get_current_user
from app.job_store import reserve_job
from app.jobs import log_event


router = APIRouter(
    prefix="/api",
    tags=["Generation demo"],
)


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulate_failure: StrictBool = False


@router.post("/generate", status_code=202)
def generate(
    data: GenerateRequest,
    request: Request,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    try:
        job, created = reserve_job(
            user_id=user["id"],
            idempotency_key=idempotency_key,
            simulate_failure=data.simulate_failure,
        )

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable.",
        ) from None

    log_event(
        "generation_accepted",
        job["id"],
        request_id=request.state.request_id,
        replayed=not created,
    )

    return {
        "job_id": str(job["id"]),
        "status": job["status"],
        "replayed": not created,
    }


@router.get("/jobs/{job_id}")
def get_job(
    job_id: UUID,
    user: dict = Depends(get_current_user),
):
    try:
        with get_connection(user["id"]) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id,
                        status,
                        attempts,
                        result,
                        error_code
                    FROM generation_jobs
                    WHERE id = %s
                      AND user_id = %s
                    """,
                    (job_id, user["id"]),
                )
                job = cursor.fetchone()

    except psycopg.OperationalError:
        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable.",
        ) from None

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    return {
        "job_id": str(job["id"]),
        "status": job["status"],
        "attempts": job["attempts"],
        "result": job["result"],
        "error_code": job["error_code"],
    }

@router.get("/demo-content")
def demo_content(user: dict = Depends(get_current_user)):
    return {"fictional": True, "items": [
        {"id": number, "title": f"Fictional classroom resource {number:02d}"}
        for number in range(1, 21)
    ]}

@router.get("/jobs/{job_id}/artifact")
def job_artifact(job_id: UUID, user: dict = Depends(get_current_user)):
    job = get_job(job_id, user)
    if job["status"] != "finished":
        raise HTTPException(409, "Artifact is not available.")
    return JSONResponse(
        {"fictional": True, "job_id": str(job_id), "result": job["result"]},
        headers={"Content-Disposition": f'attachment; filename="job-{job_id}.json"'},
    )

@router.get("/admin/summary")
def admin_summary(user: dict = Depends(get_current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator role required.")
    return {"status": "authorized", "message": "Fictional admin access confirmed."}
