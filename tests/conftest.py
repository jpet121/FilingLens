import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest
from fastapi.testclient import TestClient
from filinglens.app import create_app


class Credentials(dict):
    def __repr__(self):
        return "<generated local test credentials>"


@pytest.fixture
def desk(tmp_path, monkeypatch, request):
    monkeypatch.setenv("FILINGLENS_HOME", str(tmp_path))
    monkeypatch.setenv("FILINGLENS_SCHEMA", "fl_test_" + uuid.uuid4().hex)
    monkeypatch.setenv(
        "FILINGLENS_DSN",
        os.environ.get(
            "FILINGLENS_TEST_DSN",
            "host=127.0.0.1 port=55432 dbname=filinglens user=filinglens sslmode=require",
        ),
    )
    archive = getattr(request, "param", "full")
    subprocess.run(
        [sys.executable, "-m", "filinglens", "init", "--archive", archive],
        check=True,
        capture_output=True,
    )
    credentials = Credentials(json.loads((tmp_path / "credentials.json").read_text()))
    with TestClient(create_app(), base_url="https://testserver") as client:
        yield client, credentials


def sign_in(client, credentials, username="analyst"):
    response = client.post(
        "/api/v1/session",
        json={"username": username, "password": credentials[username]},
    )
    assert response.status_code == 200, response.text
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return response.json()
