import os
import time

import psycopg
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue

from app.database import get_connection
from app.jobs import log_event
from app.reconciliation import reconcile_jobs


redis_connection = Redis.from_url(
    os.environ["REDIS_URL"],
    socket_connect_timeout=3,
    socket_timeout=3,
)

queue = Queue(
    "generations",
    connection=redis_connection,
)


def dispatch_one():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, attempts
                FROM generation_jobs
                WHERE status = 'queued'
                  AND attempts < 3
                  AND (
                      dispatched_at IS NULL
                      OR dispatched_at <
                          now() - interval '30 seconds'
                  )
                ORDER BY created_at
                LIMIT 1
                FOR UPDATE SKIP LOCKED
                """
            )
            job = cursor.fetchone()

            if job is None:
                return False

            rq_job_id = (
                f"generation-{job['id']}"
                f"-attempt-{job['attempts'] + 1}"
            )

            existing = queue.fetch_job(rq_job_id)
            should_enqueue = True

            if existing is not None:
                status = existing.get_status(refresh=True)
                status_value = status.value if status else None

                if status_value in (
                    "queued",
                    "started",
                    "deferred",
                    "scheduled",
                ):
                    should_enqueue = False
                else:
                    existing.delete()

            if should_enqueue:
                queue.enqueue(
                    "app.jobs.process_generation",
                    str(job["id"]),
                    job_id=rq_job_id,
                    job_timeout=90,
                    result_ttl=86400,
                    failure_ttl=86400,
                )

            cursor.execute(
                """
                UPDATE generation_jobs
                SET dispatched_at = now()
                WHERE id = %s
                """,
                (job["id"],),
            )

    if should_enqueue:
        log_event("job_dispatched", job["id"])

    return True


def run_dispatcher():
    while True:
        try:
            reconcile_jobs()

            redis_connection.set(
                "edxso:dispatcher:heartbeat",
                str(time.time()),
                ex=30,
            )

            for _ in range(20):
                if not dispatch_one():
                    break

        except (RedisError, psycopg.Error) as error:
            log_event(
                "dispatcher_retry",
                None,
                error_type=type(error).__name__,
            )

        time.sleep(3)


if __name__ == "__main__":
    run_dispatcher()