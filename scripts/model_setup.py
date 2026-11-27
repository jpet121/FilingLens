"""Install pinned public encoder assets once, verify every byte, and run offline."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from filinglens.semantic_model import HASHES, REVISION, MODEL_ID

ASSETS = dict(
    HASHES,
    **{
        "README.md": "dcd602d2fd35c203a247304a06fec6654a12f7941b739f9221a064fe8dc3b7f0",
        "config.json": "953f9c0d463486b10a6871cc2fd59f223b2c70184f49815e7efbcab5d8908b41",
    },
)


def install(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name, digest in ASSETS.items():
        target = directory / name
        if (
            target.is_file()
            and hashlib.sha256(target.read_bytes()).hexdigest() == digest
        ):
            continue
        remote = "onnx/model.onnx" if name == "model.onnx" else name
        url = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{remote}"
        temporary = target.with_suffix(target.suffix + ".download")
        try:
            with urllib.request.urlopen(url, timeout=90) as response, temporary.open(
                "wb"
            ) as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
            if hashlib.sha256(temporary.read_bytes()).hexdigest() != digest:
                raise RuntimeError("Pinned model asset checksum mismatch: " + name)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    (directory / "manifest.json").write_text(
        json.dumps(
            {"model": MODEL_ID, "license": "Apache-2.0", "sha256": ASSETS}, indent=2
        )
    )
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path)
    parser.add_argument("--model-dir", type=Path)
    args = parser.parse_args()
    runtime = args.runtime
    if runtime is None and args.model_dir is None:
        marker = ROOT / ".local-runtime.json"
        local = json.loads(marker.read_text()) if marker.exists() else {}
        runtime = (
            Path(local["runtime"])
            if local.get("project_root") == str(ROOT)
            else ROOT / ".runtime"
        )
    directory = install(
        (args.model_dir or runtime / "models/all-MiniLM-L6-v2").resolve()
    )
    if runtime is not None:
        env_file = runtime / "environment.json"
        environment = json.loads(env_file.read_text())
        environment["FILINGLENS_SEMANTIC_MODEL"] = str(directory)
        env_file.write_text(json.dumps(environment, indent=2))
    print("Verified local model: " + MODEL_ID)


if __name__ == "__main__":
    main()
