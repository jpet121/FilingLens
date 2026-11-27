"""Verify byte identities of the unchanged requirements, design capture and receipts."""

import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
manifest = json.loads((root / "specs/frozen-sha256.json").read_text())
failures = []
for item in manifest:
    path = root / item["path"]
    if (
        not path.exists()
        or hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]
    ):
        failures.append(item["path"])
print(
    json.dumps(
        {"files": len(manifest), "unchanged": not failures, "failures": failures}
    )
)
raise SystemExit(bool(failures))
