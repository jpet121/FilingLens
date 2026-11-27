"""Public, explicitly fictional operating-volume fixture preparation."""

from .contracts import SourceRecord
from .research import ingest


def prepare(tx, documents):
    if not 1 <= documents <= 15000:
        raise ValueError(
            "Document count must be within the authorized operating envelope"
        )
    count = tx.connection.execute(
        "SELECT count(*) FROM source_catalog WHERE parent_id IS NULL"
    ).fetchone()[0]
    for index in range(max(0, documents - count)):
        identity = f"volume-{index:05d}"
        ingest(
            tx,
            SourceRecord(
                evidence_id=identity,
                source_id="edgar",
                issuer_id="alder",
                source_type="8-K",
                item_id=f"0000123456-26-{100000+index:06d}",
                locator="Synthetic operating-volume passage",
                publisher_or_form="Fictional operating fixture",
                publication_or_acceptance_at="2026-05-01T00:00:00Z",
                verified_available_at="2026-05-01T00:00:00Z",
                observed_at="2026-05-01T00:00:00Z",
                content=f"Fictional historical revenue item {index}. Used only for operating-volume measurement.",
                mode="synthetic",
                proof_kind="authenticated_metadata",
                logical_id=identity,
            ),
        )
    actual = tx.connection.execute(
        "SELECT count(*) FROM source_catalog WHERE parent_id IS NULL"
    ).fetchone()[0]
    return {"documents": actual, "mode": "fixture", "live_integration": False}
