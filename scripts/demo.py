"""Prepare a fresh rehearsal or verify the running local app without exposing passwords."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "preflight"])
    parser.add_argument("--new-run", action="store_true")
    parser.add_argument("--url", default="https://127.0.0.1:8843")
    args = parser.parse_args()
    marker = ROOT / ".local-runtime.json"
    local = json.loads(marker.read_text()) if marker.exists() else {}
    runtime = (
        Path(local["runtime"]).resolve()
        if local.get("project_root") == str(ROOT)
        else ROOT / ".runtime"
    )
    python = runtime / "venv/Scripts/python.exe"
    if not python.is_file():
        raise SystemExit("Run python scripts/dev.py setup first.")
    environment = dict(
        os.environ, **json.loads((runtime / "environment.json").read_text())
    )
    private = Path(environment["FILINGLENS_HOME"])
    credentials = json.loads((private / "credentials.json").read_text())
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=private,
        prefix="demo-auth-",
        suffix=".tmp",
        delete=False,
    ) as handle:
        handle.write(credentials["compliance"])
        password_file = Path(handle.name)
    try:
        command = [
            str(python),
            "-m",
            "filinglens",
            "prepare-demo" if args.command == "prepare" else "demo-preflight",
            "--actor",
            "compliance",
            "--password-file",
            str(password_file),
        ]
        if args.command == "prepare" and args.new_run:
            command += ["--new-run"]
        if args.command == "preflight":
            command += ["--url", args.url, "--ca-file", str(runtime / "tls/server.crt")]
        result = subprocess.run(
            command,
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    finally:
        password_file.unlink(missing_ok=True)
    if result.stdout.strip():
        report = json.loads(result.stdout)
        reports = private / "demo"
        reports.mkdir(exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = reports / (args.command + "-" + stamp + ".json")
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if args.command == "prepare":
            print(
                "Prepared rehearsal "
                + report["run_id"]
                + " with "
                + str(len(report["briefs"]))
                + " actual saved briefs."
            )
            print(
                "Existing work and passwords were preserved. Open Demo guide in the application."
            )
        else:
            print(
                report["verdict"]
                + ": "
                + str(report["passed"])
                + " checks passed, "
                + str(report["failed"])
                + " failed across "
                + str(len(report["users"]))
                + " users."
            )
            for failure in [row for row in report["checks"] if not row["passed"]]:
                print(
                    failure["actor_id"]
                    + " / "
                    + failure["case_id"]
                    + ": "
                    + failure["failure"]
                )
        print("Receipt: " + str(path))
    elif result.stderr.strip():
        # Application CLI errors are sanitized. Do not print the command or environment.
        print(result.stderr.strip(), file=sys.stderr)
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
