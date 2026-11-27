"""Public HTTP behavior against a real TLS database with a stalled first handshake."""

from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import os
import select
import socket
import socketserver
import threading
import time

from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from filinglens.app import create_app
from conftest import sign_in


@contextmanager
def stalled_first_handshake(dsn, fault_connection=1):
    target = conninfo_to_dict(dsn)
    first = threading.Event()
    stop = threading.Event()
    lock = threading.Lock()
    accepted = 0

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            nonlocal accepted
            with lock:
                accepted += 1
                number = accepted
            if number == fault_connection:
                # No bytes reach PostgreSQL on this connection: no action can commit.
                first.set()
                stop.wait(4)
                return
            try:
                with socket.create_connection(
                    (target["host"], int(target["port"])), timeout=2
                ) as upstream:
                    while not stop.is_set():
                        ready, _, _ = select.select(
                            [self.request, upstream], [], [], 0.1
                        )
                        for source in ready:
                            data = source.recv(65536)
                            if not data:
                                return
                            (
                                upstream if source is self.request else self.request
                            ).sendall(data)
            except OSError:
                return

    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    with Server(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        thread.start()
        try:
            yield make_conninfo(
                dsn, host="127.0.0.1", port=server.server_address[1]
            ), first
        finally:
            stop.set()
            server.shutdown()
            thread.join(timeout=2)


def test_login_recovers_a_failed_database_startup_before_any_action_commits(
    desk, monkeypatch
):
    _, credentials = desk
    with stalled_first_handshake(os.environ["FILINGLENS_DSN"]) as (dsn, first):
        monkeypatch.setenv("FILINGLENS_DSN", dsn)
        with TestClient(create_app(), base_url="https://testserver") as client:
            started = time.monotonic()
            response = client.post(
                "/api/v1/session",
                json={"username": "analyst", "password": credentials["analyst"]},
            )
            assert first.is_set()
            assert response.status_code == 200, response.text
            assert response.json()["actor"]["id"] == "analyst"
            assert time.monotonic() - started < 5.5


def test_one_stalled_authenticated_lookup_does_not_freeze_another_user(
    desk, monkeypatch
):
    client, credentials = desk
    sign_in(client, credentials)
    cookie = client.cookies.get("filinglens_session")
    with stalled_first_handshake(os.environ["FILINGLENS_DSN"]) as (dsn, first):
        monkeypatch.setenv("FILINGLENS_DSN", dsn)
        with TestClient(create_app(), base_url="https://testserver") as shared:
            with ThreadPoolExecutor(max_workers=2) as executor:
                delayed = executor.submit(
                    shared.get,
                    "/api/v1/session",
                    headers={"Cookie": "filinglens_session=" + cookie},
                )
                assert first.wait(timeout=3)
                independent = executor.submit(shared.get, "/")
                # The first database handshake lasts two seconds; an unrelated page must not wait for it.
                response = independent.result(timeout=1.2)
                assert (
                    response.status_code == 200
                    and "Sign in to the research desk" in response.text
                )
                assert delayed.result(timeout=5).status_code == 200


def test_a_database_stall_while_recording_a_denial_does_not_freeze_other_users(
    desk, monkeypatch
):
    client, credentials = desk
    sign_in(client, credentials, "outsider")
    cookie = client.cookies.get("filinglens_session")
    # Fault a later network connection in a real denied request, after session/source reads.
    with stalled_first_handshake(os.environ["FILINGLENS_DSN"], fault_connection=3) as (
        dsn,
        first,
    ):
        monkeypatch.setenv("FILINGLENS_DSN", dsn)
        with TestClient(create_app(), base_url="https://testserver") as shared:
            with ThreadPoolExecutor(max_workers=2) as executor:
                delayed = executor.submit(
                    shared.get,
                    "/api/v1/passages/F1",
                    headers={"Cookie": "filinglens_session=" + cookie},
                )
                assert first.wait(timeout=3)
                independent = executor.submit(shared.get, "/")
                response = independent.result(timeout=1.2)
                assert (
                    response.status_code == 200
                    and "Sign in to the research desk" in response.text
                )
                denied = delayed.result(timeout=5)
                assert (
                    denied.status_code == 403
                    and denied.json()["error_code"] == "FORBIDDEN"
                )
