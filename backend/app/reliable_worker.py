"""Keep RQ discovery metadata recoverable after expired keys or Redis state loss."""
from rq import Worker
from rq import worker_registration
from rq.utils import now

class ResilientWorker(Worker):
    def heartbeat(self, timeout=None, pipeline=None):
        # A job-specific heartbeat must not shorten the idle worker lifetime.
        minimum_lifetime = self.worker_ttl + 60
        effective_timeout = max(timeout or 0, minimum_lifetime)
        if self.birth_date is None:
            self.birth_date = now()
        super().heartbeat(timeout=effective_timeout, pipeline=pipeline)
        connection = pipeline if pipeline is not None else self.connection
        # The upstream heartbeat only updates last_heartbeat. Restore the full
        # discovery metadata too, without changing current-job/counter fields.
        connection.hset(self.key, mapping=self.serialize())
        worker_registration.register(self, pipeline=pipeline)
