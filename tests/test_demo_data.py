"""Demo provisioning is explicit, additive and authenticated at the public CLI."""

import json
from collections import Counter
from pathlib import Path
from conftest import sign_in
from test_ingestion import cli
from test_administration import authorized_file


def test_demo_seed_adds_all_types_and_keeps_roles_and_source_scope(desk, tmp_path):
    client, credentials = desk
    result = cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    assert result["passage_versions"] == 84
    assert result["document_versions"] == 60
    assert len(result["issuer_ids"]) == 3
    assert all(value == 4 for value in result["counts_by_issuer_type"].values())
    again = cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    assert again["manifest_hash"] == result["manifest_hash"]
    assert again["passage_versions"] == 84 and again["already_prepared"] is True
    sign_in(client, credentials, "outsider")
    actor = client.get("/api/v1/session").json()["actor"]
    assert actor["issuers"] == ["cedar"] and actor["scope"] == "outside"
    assert client.get("/api/v1/passages/F1").status_code == 403
    sign_in(client, credentials, "operator")
    assert client.get("/api/v1/session").json()["actor"]["issuers"] == []
    ops = client.get("/api/v1/ops/status").json()
    assert ops["jobs"] and any(job["status"] == "quarantined" for job in ops["jobs"])
    sign_in(client, credentials, "owner")
    reports = client.get("/api/v1/evaluations/reports").json()["reports"]
    assert {report["gate_id"] for report in reports} >= {"EV-06", "EV-07", "AC-035"}
    assert all(report["mode"] == "fixture" for report in reports)


def test_demo_guide_is_role_scoped_and_defaults_to_the_demo_snapshot(desk, tmp_path):
    client, credentials = desk
    cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    sign_in(client, credentials, "outsider")
    status = client.get("/api/v1/demo/status")
    assert status.status_code == 200, status.text
    info = status.json()
    assert info["prepared"] is True and info["issuer_ids"] == ["cedar"]
    assert len(info["counts_by_issuer_type"]) == 7
    assert all(key.startswith("cedar/") for key in info["counts_by_issuer_type"])
    page = client.get("/ui/demo-guide")
    assert (
        page.status_code == 200
        and "What is 2026 full-year revenue guidance?" in page.text
    )
    assert "2026-11-20T18:00:00Z" in client.get("/ui/research").text
    sign_in(client, credentials, "operator")
    info = client.get("/api/v1/demo/status").json()
    assert info["issuer_ids"] == [] and info["recipes"] == []
    assert info["actions"] and "Operations" in client.get("/ui/demo-guide").text


def test_prepare_demo_uses_real_workflow_states_for_every_role(desk, tmp_path):
    client, credentials = desk
    prepared = cli(
        "prepare-demo",
        "--new-run",
        *authorized_file(tmp_path, credentials, "compliance")
    )
    assert len(prepared["briefs"]) == 30
    run_id = prepared["run_id"]
    again = cli("prepare-demo", *authorized_file(tmp_path, credentials, "compliance"))
    assert again["run_id"] == run_id
    for name in [
        "analyst",
        "analyst2",
        "analyst3",
        "analyst4",
        "analyst5",
        "supervisor",
        "supervisor2",
        "outsider",
    ]:
        sign_in(client, credentials, name)
        info = client.get("/api/v1/demo/status").json()
        own = [item for item in info["briefs"] if item["author_id"] == name]
        states = {item["status"] for item in own}
        assert {"draft", "submitted"} <= states
        if name != "outsider":
            assert {"accepted", "returned"} <= states
        assert info["run_id"] == run_id
    sign_in(client, credentials, "outsider")
    desk_brief = next(
        item["brief_id"]
        for item in prepared["briefs"]
        if item["author_id"] == "analyst"
    )
    assert client.get("/api/v1/briefs/" + desk_brief).status_code == 403


def test_demo_filing_coverage_keeps_the_synthetic_label(desk, tmp_path):
    client, credentials = desk
    cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "demo-mode"},
        json={
            "question": "What is 2026 full-year revenue guidance?",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-11-20T18:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K"],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["coverage"]["sources"][0]["mode"] == "synthetic"


def test_all_demo_accounts_have_nonempty_verified_rehearsal_paths(desk, tmp_path):
    import subprocess, sys

    client, credentials = desk
    cli(
        "prepare-demo",
        "--new-run",
        *authorized_file(tmp_path, credentials, "compliance")
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "demo-preflight",
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    failures = [row for row in report["checks"] if not row["passed"]]
    assert failures == [], failures
    assert result.returncode == 0 and report["verdict"] == "READY"
    assert len(report["users"]) == 11
    assert (
        len(
            [
                row
                for row in report["checks"]
                if row["case_id"].startswith(("alder/", "alpine/", "cedar/"))
            ]
        )
        == 195
    )


def test_demo_preflight_blocks_an_incomplete_account_roster(desk, tmp_path):
    import subprocess, sys

    _, credentials = desk
    cli(
        "prepare-demo",
        "--new-run",
        *authorized_file(tmp_path, credentials, "compliance")
    )
    (tmp_path / "credentials.json").write_text(
        json.dumps({"operator": credentials["operator"]})
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "demo-preflight",
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    assert report["verdict"] == "BLOCKED" and result.returncode == 2
    assert any(
        row["case_id"] == "account-roster" and not row["passed"]
        for row in report["checks"]
    )


def test_current_demo_work_cannot_be_replaced_by_an_unrelated_old_draft(desk, tmp_path):
    import subprocess, sys
    from test_briefs import confirm_claim, expected
    from test_claims import ask

    client, credentials = desk
    sign_in(client, credentials)
    old_query = ask(client, cutoff="10:00", sources=["8-K"]).json()
    old = client.post(
        "/api/v1/briefs",
        json={"query_id": old_query["query_id"]},
        headers={"Idempotency-Key": "old-draft"},
    ).json()
    cli(
        "prepare-demo",
        "--new-run",
        *authorized_file(tmp_path, credentials, "compliance")
    )
    info = client.get("/api/v1/demo/status").json()
    current = next(
        item
        for item in info["briefs"]
        if item["author_id"] == "analyst" and item["status"] == "draft"
    )
    brief = client.get("/api/v1/briefs/" + current["brief_id"]).json()
    for claim in brief["answer"]["claims"]:
        confirm_claim(client, brief, claim)
    result = client.post(
        "/api/v1/briefs/" + brief["brief_id"] + "/submit",
        json=expected(brief),
        headers={"Idempotency-Key": "consume-demo-draft"},
    )
    assert result.status_code == 200, result.text
    assert client.get("/api/v1/briefs/" + old["brief_id"]).json()["status"] == "draft"
    info = client.get("/api/v1/demo/status").json()
    assert info["missing_workflow_states"] == ["draft"]
    assert "Prepare a new rehearsal" in client.get("/ui/demo-guide").text
    (tmp_path / "credentials.json").write_text(
        json.dumps({"analyst": credentials["analyst"]})
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "demo-preflight",
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    assert report["verdict"] == "BLOCKED" and result.returncode == 2
    failure = next(
        row
        for row in report["checks"]
        if row["actor_id"] == "analyst" and row["case_id"] == "owned-work"
    )
    assert (
        failure["passed"] is False
        and "Current-run work missing: draft" in failure["failure"]
    )


def test_demo_preflight_blocks_a_lost_required_issuer_grant(desk, tmp_path):
    import subprocess, sys

    _, credentials = desk
    cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    universe = json.loads(
        Path("fixtures/demo/corpus.json").read_text(encoding="utf-8")
    )["universe"]
    universe["grants"]["analyst"] = ["alder"]
    path = tmp_path / "changed-universe.json"
    path.write_text(json.dumps(universe))
    cli(
        "import-universe",
        "--file",
        str(path),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    (tmp_path / "credentials.json").write_text(
        json.dumps({"analyst": credentials["analyst"]})
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "demo-preflight",
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    failure = next(row for row in report["checks"] if row["actor_id"] == "analyst")
    assert report["verdict"] == "BLOCKED" and failure["passed"] is False
    assert failure["failure"] == "Expected demo issuer scope is unavailable"


def test_demo_preflight_blocks_corrected_evidence_in_actionable_saved_work(
    desk, tmp_path
):
    import subprocess, sys

    client, credentials = desk
    cli(
        "prepare-demo",
        "--new-run",
        *authorized_file(tmp_path, credentials, "compliance")
    )
    sign_in(client, credentials)
    info = client.get("/api/v1/demo/status").json()
    draft = next(item for item in info["briefs"] if item["status"] == "draft")
    brief = client.get("/api/v1/briefs/" + draft["brief_id"]).json()
    corpus = json.loads(Path("fixtures/demo/corpus.json").read_text(encoding="utf-8"))
    # Ranking may legitimately put the older seed F1 first. Correct a selected
    # demo fixture rather than assuming the first ranked claim's source family.
    demo_ids = {record["evidence_id"] for record in corpus["sources"]}
    identity = next(
        identity
        for claim in brief["answer"]["claims"]
        for identity in claim["evidence_ids"]
        if identity in demo_ids
    )
    original = next(
        record for record in corpus["sources"] if record["evidence_id"] == identity
    )
    correction = dict(
        original,
        evidence_id=identity + "-LATE",
        replaces=identity,
        publication_or_acceptance_at="2026-11-21T18:00:00Z",
        verified_available_at="2026-11-21T18:00:00Z",
        observed_at="2026-11-21T18:00:00Z",
    )
    path = tmp_path / "late-correction.json"
    path.write_text(json.dumps(correction))
    cli("ingest", "--file", str(path))
    assert (
        client.get("/api/v1/briefs/" + draft["brief_id"]).json()["evidence_validity"]
        == "corrected"
    )
    (tmp_path / "credentials.json").write_text(
        json.dumps({actor: credentials[actor] for actor in ["analyst", "supervisor"]})
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "demo-preflight",
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    own = next(
        row
        for row in report["checks"]
        if row["actor_id"] == "analyst" and row["case_id"] == "owned-work"
    )
    queue = next(
        row
        for row in report["checks"]
        if row["actor_id"] == "supervisor" and row["case_id"] == "review-queue"
    )
    assert own["passed"] is False and queue["passed"] is False
