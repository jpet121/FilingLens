from conftest import sign_in
from test_claims import ask
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from filinglens.app import create_app


def expected(brief):
    return {
        "expected_revision_id": brief["revision_id"],
        "expected_revision": brief["revision"],
        "expected_state": brief["status"],
    }


def test_saving_distinct_research_makes_immutable_idempotent_briefs(desk):
    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, sources=["8-K"]).json()
    response = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    )
    assert response.status_code == 201, response.text
    first = response.json()
    replay = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    )
    assert replay.status_code == 200
    assert replay.json()["revision_id"] == first["revision_id"]
    later = ask(client, cutoff="10:00", key="later", sources=["8-K"]).json()
    second = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save-later"},
        json={"query_id": later["query_id"]},
    ).json()
    assert second["brief_id"] != first["brief_id"]
    original = client.get("/api/v1/briefs/" + first["brief_id"]).json()
    assert original["cutoff"]["resolved_utc"] == "2026-06-01T09:40:00Z"


def confirm_claim(client, brief, claim):
    base = f"/api/v1/briefs/{brief['brief_id']}/revisions/{brief['revision_id']}/claims/{claim['claim_id']}"
    receipts = []
    for identity in claim["evidence_ids"]:
        response = client.post(
            base + "/inspect",
            json={"evidence_id": identity, "evidence_hash": claim["evidence_hash"]},
        )
        assert response.status_code == 200, response.text
        receipts.append(response.json()["inspection_id"])
    response = client.post(
        base + "/verify",
        json={"evidence_hash": claim["evidence_hash"], "inspection_ids": receipts},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_submission_requires_inspection_and_every_current_claim_confirmation(desk):
    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, cutoff="10:00").json()
    brief = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    ).json()
    claim = brief["answer"]["claims"][0]
    base = f"/api/v1/briefs/{brief['brief_id']}/revisions/{brief['revision_id']}/claims/{claim['claim_id']}"
    assert (
        client.post(
            base + "/verify",
            json={
                "evidence_hash": claim["evidence_hash"],
                "inspection_ids": ["invented"],
            },
        ).status_code
        == 422
    )
    confirm_claim(client, brief, claim)
    route = f"/api/v1/briefs/{brief['brief_id']}/submit"
    assert (
        client.post(
            route, headers={"Idempotency-Key": "incomplete"}, json=expected(brief)
        ).status_code
        == 422
    )
    for claim in brief["answer"]["claims"][1:]:
        confirm_claim(client, brief, claim)
    submitted = client.post(
        route, headers={"Idempotency-Key": "submit"}, json=expected(brief)
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "submitted"


def submitted_brief(client, credentials, author="analyst"):
    sign_in(client, credentials, author)
    query = ask(client, cutoff="10:00").json()
    brief = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    ).json()
    for claim in brief["answer"]["claims"]:
        confirm_claim(client, brief, claim)
    return client.post(
        f"/api/v1/briefs/{brief['brief_id']}/submit",
        headers={"Idempotency-Key": "submit"},
        json=expected(brief),
    ).json()


def test_only_one_of_two_supervisor_decisions_commits(desk):
    client, credentials = desk
    brief = submitted_brief(client, credentials)

    def decide(name, decision):
        with TestClient(create_app(), base_url="https://testserver") as reviewer:
            sign_in(reviewer, credentials, name)
            return reviewer.post(
                f"/api/v1/briefs/{brief['brief_id']}/review",
                headers={"Idempotency-Key": name},
                json=dict(
                    expected(brief),
                    decision=decision,
                    reason=(
                        "Check the interpretation" if decision == "returned" else None
                    ),
                ),
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(
            pool.map(
                lambda args: decide(*args),
                [("supervisor", "accepted"), ("supervisor2", "returned")],
            )
        )
    assert sorted(statuses) == [200, 409]
    reopened = client.get("/api/v1/briefs/" + brief["brief_id"]).json()
    assert (
        len([h for h in reopened["history"] if h["action"] in ["accepted", "returned"]])
        == 1
    )


def test_new_revision_supersedes_acceptance_and_requires_fresh_confirmations(desk):
    client, credentials = desk
    brief = submitted_brief(client, credentials)
    sign_in(client, credentials, "supervisor")
    accepted = client.post(
        f"/api/v1/briefs/{brief['brief_id']}/review",
        headers={"Idempotency-Key": "accept"},
        json=dict(expected(brief), decision="accepted"),
    ).json()
    sign_in(client, credentials)
    refreshed = ask(client, cutoff="10:00", key="refreshed").json()
    revision = client.post(
        f"/api/v1/briefs/{brief['brief_id']}/revisions",
        headers={"Idempotency-Key": "revise"},
        json=dict(expected(accepted), query_id=refreshed["query_id"]),
    )
    assert revision.status_code == 201, revision.text
    assert revision.json()["revision"] == 2
    assert revision.json()["confirmations"] == []
    old = client.get(
        f"/api/v1/briefs/{brief['brief_id']}/revisions/{brief['revision_id']}"
    ).json()
    assert old["status"] == "superseded"


def test_correcting_a_claim_creates_a_new_revision_with_fresh_verification(desk):
    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, cutoff="10:00").json()
    brief = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    ).json()
    claim = next(
        c for c in brief["answer"]["claims"] if c["claim_type"] == "publisher_report"
    )
    base = f"/api/v1/briefs/{brief['brief_id']}/revisions/{brief['revision_id']}/claims/{claim['claim_id']}"
    choices = client.get(base + "/correction-options")
    assert choices.status_code == 200
    risk = next(
        c for c in choices.json()["items"] if c["claim_type"] == "bounded_inference"
    )
    changed = client.post(
        f"/api/v1/briefs/{brief['brief_id']}/correct",
        headers={"Idempotency-Key": "correct"},
        json=dict(
            expected(brief),
            claim_id=claim["claim_id"],
            replacement_support_record_id=risk["support_record_id"],
        ),
    )
    assert changed.status_code == 201, changed.text
    revision = changed.json()
    assert revision["revision"] == 2 and revision["confirmations"] == []
    assert any(
        c["claim_type"] == "bounded_inference" for c in revision["answer"]["claims"]
    )
    for current in revision["answer"]["claims"]:
        confirm_claim(client, revision, current)
    assert (
        client.post(
            f"/api/v1/briefs/{brief['brief_id']}/submit",
            headers={"Idempotency-Key": "submit"},
            json=expected(revision),
        ).status_code
        == 200
    )


def test_browser_brief_fragment_exposes_real_inspect_confirm_submit_actions(desk):
    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, sources=["8-K"]).json()
    brief = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    ).json()
    fragment = client.get("/ui/briefs/" + brief["brief_id"])
    assert fragment.status_code == 200
    assert "data-inspect-claim" in fragment.text
    assert "data-confirm-claim" in fragment.text
    assert "Submit for review" in fragment.text
