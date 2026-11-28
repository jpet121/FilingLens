"""Check public documentation, tracked-file boundaries and Python syntax offline."""

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DOCS = (
    "README.md", "START_HERE.md", "DEMO.txt", "VERIFICATION.md", "SECURITY.md",
    "CONTRIBUTING.md", "THIRD_PARTY_NOTICES.md", "docs/editorial-review.md",
    "docs/github-publication-plan.md",
    "DEPLOYMENT.md", "docs/readiness.md",
    "docs/deployment-completion.md", "docs/deployment-review.md",
)


def main():
    failures = []
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode().split("\0")
    tracked = [name for name in tracked if name]
    forbidden = {
        "credentials.json", "environment.json", "bootstrap.json", "bootstrap.password",
        ".local-runtime.json", "secrets.json", ".env",
    }
    python_files = 0
    for name in tracked:
        path = ROOT / name
        if (
            path.name in forbidden
            or path.suffix in {".key", ".pem", ".dump", ".onnx", ".bundle", ".password"}
            or any(part in {".runtime", ".venv", "pgdata", "browser-profiles", "private"} for part in path.parts)
        ):
            failures.append("private runtime file: " + name)
        if path.suffix == ".py":
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=name)
                python_files += 1
            except (SyntaxError, UnicodeError) as error:
                failures.append(f"invalid Python syntax: {name}: {type(error).__name__}")

    links = 0
    for name in PUBLIC_DOCS:
        path = ROOT / name
        if not path.is_file():
            failures.append("missing public document: " + name)
            continue
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "mailto:", "#")):
                continue
            destination = (path.parent / target.split("#", 1)[0]).resolve()
            links += 1
            if not destination.is_relative_to(ROOT) or not destination.exists():
                failures.append("broken local link in " + name + ": " + target)

    frozen = json.loads((ROOT / "specs/frozen-sha256.json").read_text())
    for record in frozen:
        path = ROOT / record["path"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            failures.append("changed frozen artifact: " + record["path"])

    print(json.dumps({
        "scope": "Offline publication checks; not application or browser verification",
        "tracked_files": len(tracked), "python_syntax_files": python_files,
        "public_documents": len(PUBLIC_DOCS), "local_links_checked": links,
        "frozen_artifacts_checked": len(frozen), "failures": failures,
    }, indent=2))
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
