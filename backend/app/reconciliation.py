from app.database import get_connection
from app.jobs import log_event


def reconcile_one(job_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id
                FROM generation_jobs
                WHERE id = %s
                """,
                (job_id,),
            )
            owner = cursor.fetchone()

            if owner is None:
                return None

            # Use the same lock order as credit settlement.
            cursor.execute(
                """
                SELECT user_id
                FROM wallets
                WHERE user_id = %s
                FOR UPDATE
                """,
                (owner["user_id"],),
            )

            if cursor.fetchone() is None:
                raise RuntimeError("Job owner has no wallet.")

            cursor.execute(
                """
                SELECT
                    status,
                    attempts,
                    credit_cost,
                    (
                        lease_expires_at IS NULL
                        OR lease_expires_at <= now()
                    ) AS lease_stale,
                    (
                        created_at <=
                        now() - interval '30 minutes'
                    ) AS too_old
                FROM generation_jobs
                WHERE id = %s
                FOR UPDATE
                """,
                (job_id,),
            )
            job = cursor.fetchone()

            if job is None:
                return None

            if job["status"] == "running":
                if not job["lease_stale"]:
                    return None

            elif job["status"] == "queued":
                if not job["too_old"] and job["attempts"] < 3:
                    return None

            else:
                return None

            can_retry = (
                job["status"] == "running"
                and job["attempts"] < 3
                and not job["too_old"]
            )

            if can_retry:
                cursor.execute(
                    """
                    UPDATE generation_jobs
                    SET status = 'queued',
                        lease_token = NULL,
                        lease_expires_at = NULL,
                        dispatched_at = NULL,
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (job_id,),
                )
                action = "retry_queued"

            else:
                cursor.execute(
                    """
                    UPDATE wallets
                    SET reserved_credits =
                        reserved_credits - %s
                    WHERE user_id = %s
                      AND reserved_credits >= %s
                    """,
                    (
                        job["credit_cost"],
                        owner["user_id"],
                        job["credit_cost"],
                    ),
                )

                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Credit reservation is inconsistent."
                    )

                cursor.execute(
                    """
                    INSERT INTO credit_events (job_id, kind)
                    VALUES (%s, 'released')
                    """,
                    (job_id,),
                )

                error_code = (
                    "JOB_EXPIRED"
                    if job["too_old"]
                    else "WORKER_RETRIES_EXHAUSTED"
                )

                cursor.execute(
                    """
                    UPDATE generation_jobs
                    SET status = 'failed',
                        result = NULL,
                        error_code = %s,
                        lease_token = NULL,
                        lease_expires_at = NULL,
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (error_code, job_id),
                )
                action = "reservation_released"

    return action


def reconcile_jobs():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id
                FROM generation_jobs
                WHERE (
                    status = 'running'
                    AND (
                        lease_expires_at IS NULL
                        OR lease_expires_at <= now()
                    )
                )
                OR (
                    status = 'queued'
                    AND (
                        attempts >= 3
                        OR created_at <=
                            now() - interval '30 minutes'
                    )
                )
                ORDER BY created_at
                LIMIT 50
                """
            )
            jobs = cursor.fetchall()

    for job in jobs:
        action = reconcile_one(job["id"])

        if action is not None:
            log_event(
                "job_reconciled",
                job["id"],
                action=action,
            )