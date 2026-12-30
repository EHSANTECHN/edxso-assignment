from psycopg.types.json import Jsonb

from app.database import get_connection


def settle_job(
    job_id,
    lease_token,
    succeeded,
    result=None,
    error_code=None,
):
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
                return False

            # Always lock the wallet before locking the job.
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
                SELECT status, lease_token, credit_cost
                FROM generation_jobs
                WHERE id = %s
                FOR UPDATE
                """,
                (job_id,),
            )
            job = cursor.fetchone()

            if job["status"] != "running":
                return False

            if job["lease_token"] is None:
                return False

            if str(job["lease_token"]) != str(lease_token):
                return False

            cost = job["credit_cost"]
            deduction = cost if succeeded else 0

            cursor.execute(
                """
                UPDATE wallets
                SET balance = balance - %s,
                    reserved_credits = reserved_credits - %s
                WHERE user_id = %s
                  AND reserved_credits >= %s
                  AND balance >= %s
                """,
                (
                    deduction,
                    cost,
                    owner["user_id"],
                    cost,
                    deduction,
                ),
            )

            if cursor.rowcount != 1:
                raise RuntimeError("Credit reservation is inconsistent.")

            cursor.execute(
                """
                INSERT INTO credit_events (job_id, kind)
                VALUES (%s, %s)
                """,
                (
                    job_id,
                    "charged" if succeeded else "released",
                ),
            )

            cursor.execute(
                """
                UPDATE generation_jobs
                SET status = %s,
                    result = %s,
                    error_code = %s,
                    lease_token = NULL,
                    lease_expires_at = NULL,
                    updated_at = now()
                WHERE id = %s
                """,
                (
                    "finished" if succeeded else "failed",
                    Jsonb(result) if succeeded else None,
                    None if succeeded else error_code,
                    job_id,
                ),
            )

    return True