"""Explicit fictional demo data; preparation never grants acceptance or clears controls."""

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from .administration import import_universe
from .contracts import (
    Closed,
    SourceRecord,
    SourceType,
    UniverseConfiguration,
    QueryRequest,
)
from .evaluations import evaluate
from .research import Failure, authorize, ingest, grant
from .storage import now, sha
from .worker import enqueue, work

ROOT = Path(__file__).resolve().parent.parent

ROLES = ("analyst", "supervisor", "operator", "compliance", "owner")

# The recording contract is independent of whichever credentials happen to remain on disk.
DEMO_ROSTER = {
    **{
        name: "analyst"
        for name in [
            "analyst",
            "analyst2",
            "analyst3",
            "analyst4",
            "analyst5",
            "outsider",
        ]
    },
    "supervisor": "supervisor",
    "supervisor2": "supervisor",
    "operator": "operator",
    "compliance": "compliance",
    "owner": "owner",
}


def expected_demo_issuers(identity):
    if identity == "outsider":
        return {"cedar"}
    if DEMO_ROSTER.get(identity) in ["analyst", "supervisor"]:
        return {"alder", "alpine"}
    return set()


def expected_workflow_states(identity):
    return ["draft", "submitted"] + (
        [] if identity == "outsider" else ["accepted", "returned"]
    )


class DemoRecipe(Closed):
    id: str
    title: str
    question: str
    as_of_utc: str
    source_types: list[SourceType]
    expected_status: Literal["answered", "partial"]
    minimum_claims: int = Field(ge=1)
    evidence_type: SourceType | None = None
    claim_type: (
        Literal["issuer_disclosure", "publisher_report", "bounded_inference"] | None
    ) = None
    percent_change: str | None = None

    @model_validator(mode="after")
    def query_shape(self):
        QueryRequest(
            question=self.question,
            issuer_ids=["validation"],
            as_of_utc=self.as_of_utc,
            display_timezone="UTC",
            source_types=self.source_types,
        )
        return self


class DemoCorpus(Closed):
    demo_id: str
    mode: Literal["fixture"]
    description: str
    default_cutoff_utc: str
    universe: UniverseConfiguration
    sources: list[SourceRecord] = Field(min_length=1, max_length=500)
    recipes: list[DemoRecipe] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def consistent(self):
        ids = {source.evidence_id for source in self.sources}
        issuers = {issuer.issuer_id for issuer in self.universe.issuers}
        if len(ids) != len(self.sources) or len(
            {recipe.id for recipe in self.recipes}
        ) != len(self.recipes):
            raise ValueError("Demo identities must be unique")
        counts = Counter(
            (source.issuer_id, source.source_type) for source in self.sources
        )
        types = ["10-K", "10-K/A", "10-Q", "10-Q/A", "8-K", "8-K/A", "news"]
        if any(
            source.mode != "synthetic"
            or source.issuer_id not in issuers
            or not source.content
            or not source.content.strip()
            for source in self.sources
        ):
            raise ValueError("Only declared fictional issuer records are allowed")
        if any(counts[issuer, kind] < 4 for issuer in issuers for kind in types):
            raise ValueError("Each issuer needs at least four versions of every type")
        return self


class DemoBriefLink(Closed):
    brief_id: str
    author_id: str
    label: str
    status: str


class DemoInfo(Closed):
    prepared: bool
    demo_id: str | None
    mode: Literal["fixture"] = "fixture"
    default_cutoff_utc: str
    issuer_ids: list[str]
    counts_by_issuer_type: dict[str, int]
    counts_by_type: dict[str, int]
    recipes: list[DemoRecipe]
    actions: list[str]
    briefs: list[DemoBriefLink]
    run_id: str | None
    missing_workflow_states: list[str]


def demo_info(tx, actor_id):
    actor = authorize(tx, actor_id, ROLES)
    corpus, _ = load_corpus()
    prepared = tx.get("configuration", "demo")
    research = actor["role"] in ["analyst", "supervisor"]
    counts = Counter()
    if prepared and research:
        for record in corpus.sources:
            if grant(tx, actor, record.model_dump(), "metadata"):
                saved = tx.get("source", record.evidence_id)
                if saved and saved.get("content") is not None:
                    counts[record.issuer_id + "/" + record.source_type] += 1
    actions = {
        "analyst": [
            "Use the exact research phrases below.",
            "Open an owned draft, inspect every material claim and submit it.",
        ],
        "supervisor": [
            "Use the research phrases below.",
            "Open a submitted brief by another author from the prepared work list.",
            "Accept or return that exact revision; a return requires a reason.",
        ],
        "operator": [
            "Open Operations to show completed, retried and quarantined ingestion jobs.",
            "Show checkpoints, the spend ledger and synthesis state.",
            "Keep synthesis enabled while recording research. Pause is an optional final action; restoration still requires Owner evidence.",
        ],
        "compliance": [
            "Open Audit to show actual ingestion, verification and review events.",
            "Open Evaluation evidence to show the populated fixture reports and held operating gate.",
        ],
        "owner": [
            "Open Operations to inspect controls and recovery state.",
            "Open Evaluation evidence and Audit. Fixture scores do not grant application acceptance.",
            "Restoration is a separate evidence-bound action; no approval gate is bypassed for this demo.",
        ],
    }[actor["role"]]
    links = []
    run = tx.get("configuration", "demo_workflows")
    if prepared and run and research:
        from .briefs import access

        for item in run["briefs"]:
            try:
                _, brief, revision = access(tx, actor_id, item["brief_id"])
            except Failure:
                continue
            if (
                revision["author_id"] == actor_id
                or actor["role"] == "supervisor"
                and revision["status"] == "submitted"
            ):
                links.append(
                    DemoBriefLink(
                        brief_id=brief["brief_id"],
                        author_id=revision["author_id"],
                        label=item["label"],
                        status=revision["status"],
                    )
                )
    links.sort(
        key=lambda item: (item.author_id != actor_id, item.author_id, item.label)
    )
    return DemoInfo(
        prepared=prepared is not None,
        demo_id=corpus.demo_id if prepared else None,
        default_cutoff_utc=(
            corpus.default_cutoff_utc if prepared else "2026-06-01T09:40:00Z"
        ),
        issuer_ids=[
            issuer.issuer_id
            for issuer in corpus.universe.issuers
            if issuer.issuer_id in actor["issuers"]
        ],
        counts_by_issuer_type=dict(counts),
        counts_by_type=(
            dict(Counter(source.source_type for source in corpus.sources))
            if prepared and not research
            else {}
        ),
        recipes=corpus.recipes if prepared and research else [],
        actions=actions,
        briefs=links,
        run_id=run["run_id"] if run else None,
        missing_workflow_states=(
            [
                state
                for state in expected_workflow_states(actor_id)
                if not any(
                    item.author_id == actor_id
                    and item.label == "Demo " + state.title()
                    and item.status == state
                    for item in links
                )
            ]
            if research
            else []
        ),
    )


def load_corpus():
    raw = (ROOT / "fixtures/demo/corpus.json").read_bytes()
    return (
        DemoCorpus.model_validate_json(raw),
        "sha256:" + hashlib.sha256(raw).hexdigest(),
    )


def fixture_reports(tx):
    timing = {
        "kind": "EV-06",
        "mode": "fixture",
        "assignments": [
            {
                "id": str(index),
                "broker_id": "fictional-" + str(index // 4),
                "manual_minutes": "20",
                "assisted_minutes": "12",
                "brief_complete": True,
                "manual_corrections": 1,
                "assisted_corrections": 0,
            }
            for index in range(24)
        ],
    }
    ratings = {
        "kind": "EV-07",
        "mode": "fixture",
        "assignments": [
            {
                "id": str(index),
                "broker_id": "fictional-" + str(index // 4),
                "manual": {"ratings": [[2, 1, 1, 1], [2, 1, 1, 1]], "critical": False},
                "assisted": {
                    "ratings": [[2, 2, 1, 1], [2, 2, 1, 1]],
                    "critical": False,
                },
            }
            for index in range(24)
        ],
    }
    operating = {
        "kind": "AC-035",
        "mode": "fixture",
        "manifest": {
            "host": "fictional demo manifest",
            "policy": "demo-v1",
            "staffed_window": "not observed",
            "browser_versions": {},
            "documents": 84,
            "concurrent_users": 1,
            "metric_methods": "Demonstration of missing-evidence handling",
        },
        "metrics": {},
    }
    ids = []
    for payload in [timing, ratings, operating]:
        result = evaluate(payload)
        report = result["report"]
        ids.append(report["report_id"])
        tx.put("report", report["report_id"], report)
        tx.put(
            "evaluation_detail",
            report["report_id"],
            {"input": payload, "details": result["details"]},
        )
    return ids


def seed_demo(tx, actor_id):
    authorize(tx, actor_id, ("compliance",))
    corpus, digest = load_corpus()
    previous = tx.get("configuration", "demo")
    if previous and previous["manifest_hash"] != digest:
        raise Failure(409, "DEMO_MANIFEST_CHANGED")
    complete = True
    for record in corpus.sources:
        saved = tx.get("source", record.evidence_id)
        if saved and saved["fingerprint"] != sha(
            json.dumps(record.model_dump(), sort_keys=True)
        ):
            raise Failure(409, "DEMO_SOURCE_CONFLICT")
        complete = complete and saved is not None and saved.get("content") is not None
    if previous and complete:
        return dict(previous, already_prepared=True)
    for source_id in ["edgar", "news"]:
        policy = tx.get("policy", source_id, {})
        if (
            any(
                not policy.get(use)
                for use in ["metadata", "excerpt", "index", "retain", "model"]
            )
            or policy.get("revoked")
            or policy.get("isolated")
        ):
            raise Failure(409, "DEMO_RIGHTS_BLOCKED")
    known = {issuer["issuer_id"]: issuer for issuer in tx.list("issuer")}
    selected = tx.get("control", "universe", {"issuer_ids": list(known)})["issuer_ids"]
    proposed = corpus.universe.model_dump()
    combined = {identity: known[identity] for identity in selected}
    for issuer in proposed["issuers"]:
        if issuer["issuer_id"] in known and issuer != known[issuer["issuer_id"]]:
            raise Failure(409, "DEMO_ISSUER_CONFLICT")
        combined[issuer["issuer_id"]] = issuer
    proposed["issuers"] = list(combined.values())
    import_universe(tx, UniverseConfiguration.model_validate(proposed), actor_id)
    for record in corpus.sources:
        ingest(tx, record)
    jobs = []
    for source_id, record in [
        ("edgar", corpus.sources[0]),
        (
            "news",
            next(
                source
                for source in reversed(corpus.sources)
                if source.source_type == "news"
            ),
        ),
    ]:
        jobs.append(
            enqueue(
                tx,
                {
                    "source_id": source_id,
                    "responses": [{"status": 200, "record": record.model_dump()}],
                },
            )["job_id"]
        )
    jobs.append(
        enqueue(
            tx,
            {
                "source_id": "edgar",
                "responses": [{"status": 200, "record": {"source_type": "20-F"}}],
            },
        )["job_id"]
    )
    news = next(source for source in corpus.sources if source.source_type == "news")
    jobs.append(
        enqueue(
            tx,
            {
                "source_id": "news",
                "responses": [
                    {"status": 503, "retry_after_seconds": 1},
                    {"status": 200, "record": news.model_dump()},
                ],
            },
        )["job_id"]
    )
    work(tx, now())
    reports = fixture_reports(tx)
    result = {
        "demo_id": corpus.demo_id,
        "manifest_hash": digest,
        "mode": "fixture",
        "description": corpus.description,
        "prepared_at": now(),
        "default_cutoff_utc": corpus.default_cutoff_utc,
        "issuer_ids": [issuer.issuer_id for issuer in corpus.universe.issuers],
        "passage_versions": len(corpus.sources),
        "document_versions": len(
            {(s.issuer_id, s.source_type, s.item_id) for s in corpus.sources}
        ),
        "counts_by_issuer_type": dict(
            Counter(s.issuer_id + "/" + s.source_type for s in corpus.sources)
        ),
        "job_ids": jobs,
        "report_ids": reports,
        "already_prepared": False,
    }
    tx.put("configuration", "demo", result)
    tx.audit(actor_id, "demo_corpus_prepared", scope=corpus.demo_id)
    return result
