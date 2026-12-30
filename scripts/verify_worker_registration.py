"""Exercise worker metadata recovery in Redis database 15, separate from jobs."""
import json
import uuid
from datetime import datetime, timezone
from redis import Redis
from rq import Worker
from app.reliable_worker import ResilientWorker

connection = Redis(host="redis", port=6379, db=15)
name = "registration_probe_" + uuid.uuid4().hex
queue_name = name
worker = ResilientWorker([queue_name], connection=connection, name=name, worker_ttl=420)
checks = []
try:
    worker.register_birth()
    connection.delete(worker.key)
    connection.srem("rq:workers", worker.key)
    connection.srem("rq:workers:" + queue_name, worker.key)
    worker.heartbeat(timeout=30)
    assert connection.hexists(worker.key, "birth")
    assert connection.hexists(worker.key, "queues")
    assert any(item.name == name for item in Worker.all(connection=connection))
    checks.append({"test": "Missing worker hash and registry membership recover on heartbeat", "result": "PASS"})
    assert connection.ttl(worker.key) >= 470
    checks.append({"test": "Short job heartbeat cannot reduce worker lifetime below 480 seconds", "result": "PASS"})
    with connection.pipeline() as pipeline:
        worker.heartbeat(timeout=1, pipeline=pipeline)
        pipeline.execute()
    assert connection.ttl(worker.key) >= 470
    checks.append({"test": "Pipeline heartbeat preserves registration and lifetime", "result": "PASS"})
    print(json.dumps({"timestamp_utc": datetime.now(timezone.utc).isoformat(), "overall": "PASS", "scope": "Dedicated Redis DB 15; exact test keys removed afterward", "checks": checks}, indent=2))
finally:
    connection.delete(worker.key)
    connection.srem("rq:workers", worker.key)
    connection.srem("rq:workers:" + queue_name, worker.key)
