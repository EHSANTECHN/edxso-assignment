from uuid import uuid4

from app.database import get_connection


def claim_job(job_id):
    lease_token = uuid4()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE generation_jobs
                SET status = 'running',
                    attempts = attempts + 1,
                    lease_token = %s,
                    lease_expires_at = now() + interval '2 minutes',
                    updated_at = now()
                WHERE id = %s
                  AND status = 'queued'
                  AND attempts < 3
                RETURNING
                    id,
                    user_id,
                    simulate_failure,
                    lease_token,
                    attempts
                """,
                (lease_token, job_id),
            )
            job = cursor.fetchone()

    return job