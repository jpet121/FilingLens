"""Public intake and temporal eligibility acceptance boundaries."""

import json
import subprocess
import sys
from pathlib import Path
import pytest
from conftest import sign_in
from test_ingestion import cli
from test_claims import ask


@pytest.mark.parametrize("form", ["10-K", "10-Q", "8-K", "10-K/A", "10-Q/A", "8-K/A"])
def test_every_allowlisted_form_preserves_its_accession_and_locator(
    desk, tmp_path, form
):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="form-" + form.replace("/", "-"),
        logical_id="form-" + form,
        source_type=form,
        publisher_or_form=form,
        item_id="0000123456-26-900001",
    )
    path = tmp_path / "form.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    passage = client.get("/api/v1/passages/" + source["evidence_id"]).json()
    assert passage["metadata"]["item_id"] == "0000123456-26-900001"
    assert passage["metadata"]["source_type"] == form
    assert passage["metadata"]["locator"] == "Outlook / paragraph 1"


@pytest.mark.parametrize("change", [{"source_type": "20-F"}, {"item_id": "missing"}])
def test_invalid_intake_never_creates_a_passage(desk, tmp_path, change):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="invalid",
        logical_id="invalid",
        **change
    )
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(source))
    result = subprocess.run(
        [sys.executable, "-m", "filinglens", "ingest", "--file", str(path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    sign_in(client, credentials)
    assert client.get("/api/v1/passages/invalid").status_code == 403
    result=ask(client).json()
    assert all(item['evidence']['metadata']['evidence_id']!='invalid' for item in result['search_results'])


def test_capture_only_bytes_become_eligible_at_capture_not_the_claimed_earlier_time(
    desk, tmp_path
):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="capture-only",
        logical_id="capture-only",
        proof_kind="immutable_capture",
        observed_at="2026-06-01T10:05:00Z",
    )
    path = tmp_path / "capture.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    for cutoff, included in [("10:04:59", False), ("10:05:00", True)]:
        response = client.post(
            "/api/v1/queries",
            headers={"Idempotency-Key": cutoff},
            json={
                "question": "full-year guidance",
                "issuer_ids": ["alder"],
                "as_of_utc": "2026-06-01T" + cutoff + "Z",
                "display_timezone": "UTC",
                "source_types": ["8-K"],
            },
        )
        assert response.status_code == 200, response.text
        ids = [
            item["evidence"]["metadata"]["evidence_id"]
            for item in response.json()["search_results"]
        ]
        assert ("capture-only" in ids) is included
