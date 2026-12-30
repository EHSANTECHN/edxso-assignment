from fastapi import HTTPException

from app.database import get_connection


def reserve_job(
    user_id,
    idempotency_key,
    simulate_failure=False,
):
    with get_connection(user_id) as connection:
        with connection.cursor() as cursor:
            # Lock this wallet until the transaction completes.
            cursor.execute(
                """
                SELECT balance, reserved_credits
                FROM wallets
                WHERE user_id = %s
                FOR UPDATE
                """,
                (user_id,),
            )
            wallet = cursor.fetchone()

            if wallet is None:
                raise HTTPException(
                    status_code=404,
                    detail="Wallet not found.",
                )

            # A repeated key must return the original job.
            cursor.execute(
                """
                SELECT
                    id, user_id, status,
                    simulate_failure, dispatched_at
                FROM generation_jobs
                WHERE user_id = %s
                  AND idempotency_key = %s
                """,
                (user_id, idempotency_key),
            )
            existing = cursor.fetchone()

            if existing is not None:
                if existing["simulate_failure"] != simulate_failure:
                    raise HTTPException(
                        status_code=409,
                        detail="This key was used with different input.",
                    )

                return existing, False

            available = (
                wallet["balance"] - wallet["reserved_credits"]
            )

            if available < 1:
                raise HTTPException(
                    status_code=402,
                    detail="Insufficient available credits.",
                )

            cursor.execute(
                """
                INSERT INTO generation_jobs (
                    user_id,
                    idempotency_key,
                    simulate_failure
                )
                VALUES (%s, %s, %s)
                RETURNING
                    id, user_id, status,
                    simulate_failure, dispatched_at
                """,
                (user_id, idempotency_key, simulate_failure),
            )
            job = cursor.fetchone()

            cursor.execute(
                """
                UPDATE wallets
                SET reserved_credits = reserved_credits + 1
                WHERE user_id = %s
                """,
                (user_id,),
            )

            cursor.execute(
                """
                INSERT INTO credit_events (job_id, kind)
                VALUES (%s, 'reserved')
                """,
                (job["id"],),
            )

    return job, True