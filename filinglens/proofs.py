"""Import signed evidence receipts from the separately operated local test boundary."""

import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

from .controls import artifact_hash, policy_hash, control
from .contracts import instant
from .research import Failure


def initialize_keys(home):
    private = home / "approval-private.key"
    if private.exists():
        return
    key = Ed25519PrivateKey.generate()
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    (home / "approval-public.key").write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    private.chmod(0o600)


def context(tx):
    state = control(tx)
    return {
        "incident_id": state["incident_id"],
        "control_version": state["version"],
        "artifact_hash": artifact_hash(),
        "policy_hash": policy_hash(tx),
        "source_ids": sorted(p["source_id"] for p in tx.list("policy")),
    }


def import_receipts(tx, receipts):
    key = serialization.load_pem_public_key(
        (tx.home / "approval-public.key").read_bytes()
    )
    allowed = {
        "receipt_id",
        "category",
        "incident_id",
        "control_version",
        "artifact_hash",
        "policy_hash",
        "source_ids",
        "verdict",
        "mode",
        "evidence_path",
        "evidence_sha256",
        "checked_at",
        "signature",
    }
    for receipt in receipts:
        try:
            if set(receipt) != allowed:
                raise ValueError("Invalid receipt fields")
            signature = base64.b64decode(receipt["signature"], validate=True)
            unsigned = {k: v for k, v in receipt.items() if k != "signature"}
            key.verify(
                signature,
                json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode(),
            )
            if (
                hashlib.sha256(Path(receipt["evidence_path"]).read_bytes()).hexdigest()
                != receipt["evidence_sha256"]
            ):
                raise ValueError("Evidence mismatch")
            age = (
                datetime.now(timezone.utc) - instant(receipt["checked_at"])
            ).total_seconds()
            if not -300 <= age <= 3600 or receipt["mode"] != "fixture":
                raise ValueError("Only current local experimental receipts accepted")
            existing = tx.get("proof", receipt["receipt_id"])
            if existing and existing != receipt:
                raise ValueError("Receipt ID is immutable")
            tx.put("proof", receipt["receipt_id"], receipt)
        except Exception:
            raise Failure(422, "RESTORATION_EVIDENCE_INVALID") from None
    tx.audit("signed-evidence-importer", "proofs_imported")
    return {"imported": len(receipts), "mode": "fixture"}
