"""Local scheduled ingestion from the same codebase and PostgreSQL job queue."""

from contextlib import asynccontextmanager
import json
import os
import threading

from .storage import now
from .worker import work


def worker_lifespan(store):
    @asynccontextmanager
    async def lifespan(app):
        stop = threading.Event()

        def poll():
            while not stop.is_set():
                try:
                    # Recovery owns this schema until reconciliation finishes.
                    if not (store.config.home / "maintenance.flag").exists():
                        from .ledger import synchronized

                        with store.transaction() as tx:
                            if synchronized(tx):
                                work(tx, now())
                    health = {"at": now(), "state": "running"}
                except Exception as error:
                    # Keep source bytes, credentials and rejected payloads out of diagnostics.
                    health = {
                        "at": now(),
                        "state": "retrying",
                        "category": type(error).__name__,
                    }
                (store.config.home / "worker-health.json").write_text(
                    json.dumps(health)
                )
                stop.wait(1)

        thread = None
        if os.environ.get("FILINGLENS_WORKER_ENABLED") == "1":
            thread = threading.Thread(
                target=poll, name="filinglens-ingestion", daemon=True
            )
            thread.start()
        try:
            yield
        finally:
            stop.set()
            if thread:
                thread.join(timeout=10)

    return lifespan
