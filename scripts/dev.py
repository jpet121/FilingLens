"""Local setup/run/test driver. Never installs or changes workflow skills."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
PG_URL = "https://get.enterprisedb.com/postgresql/postgresql-16.16-2-windows-x64-binaries.zip"
PG_SHA256 = "add1de261b150e6923266abee293f05050795e73f5356158aee4221a2170c073"


def execute(command, **kwargs):
    return subprocess.run([str(v) for v in command], check=True, cwd=ROOT, **kwargs)


def runtime_location(argument):
    if argument:
        return Path(argument).resolve()
    marker = ROOT / ".local-runtime.json"
    if marker.exists():
        local = json.loads(marker.read_text())
        if local["project_root"] == str(ROOT):
            return Path(local["runtime"]).resolve()
    return ROOT / ".runtime"


def setup(home, port):
    if os.name != "nt":
        raise RuntimeError(
            "Portable bootstrap currently targets Windows. Other hosts can use the documented existing-PostgreSQL setup."
        )
    home.mkdir(parents=True, exist_ok=True)
    identity = subprocess.check_output(
        ["whoami", "/user", "/fo", "csv", "/nh"], text=True
    ).strip()
    sid = next(csv.reader([identity]))[1]
    execute(
        [
            "icacls",
            home,
            "/inheritance:r",
            "/grant:r",
            "*" + sid + ":(OI)(CI)F",
            "/grant:r",
            "*S-1-5-18:(OI)(CI)F",
        ],
        capture_output=True,
    )
    venv = home / "venv"
    python = venv / "Scripts/python.exe"
    if not python.exists():
        execute([sys.executable, "-m", "venv", venv])
    execute(
        [python, "-m", "pip", "install", "-r", ROOT / "requirements-lock.txt"],
        stdout=subprocess.DEVNULL,
    )
    bin_path = (
        Path(os.environ["FILINGLENS_PG_BIN"])
        if os.environ.get("FILINGLENS_PG_BIN")
        else home / "postgres/pgsql/bin"
    )
    if not (bin_path / "pg_ctl.exe").exists():
        archive = home / "postgresql.zip"
        if not archive.exists():
            print("Downloading the pinned free PostgreSQL binaries.", flush=True)
            urllib.request.urlretrieve(PG_URL, archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != PG_SHA256:
            raise RuntimeError("PostgreSQL archive checksum mismatch")
        target = (home / "postgres").resolve()
        with zipfile.ZipFile(archive) as package:
            for entry in package.infolist():
                if (
                    not entry.filename.startswith(
                        ("pgsql/bin/", "pgsql/lib/", "pgsql/share/")
                    )
                    or entry.is_dir()
                ):
                    continue
                path = (target / entry.filename).resolve()
                if not path.is_relative_to(target):
                    raise RuntimeError("Archive member escapes runtime")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(package.read(entry))
    bootstrap = home / "bootstrap.json"
    if not bootstrap.exists():
        bootstrap.write_text(
            json.dumps(
                {
                    "bootstrap_password": secrets.token_urlsafe(32),
                    "application_password": secrets.token_urlsafe(32),
                    "pg_bin": str(bin_path),
                    "pg_port": port,
                },
                indent=2,
            )
        )
    settings = json.loads(bootstrap.read_text())
    data = home / "pgdata"
    password_file = home / "bootstrap.password"
    password_file.write_text(settings["bootstrap_password"])
    if not (data / "PG_VERSION").exists():
        execute(
            [
                bin_path / "initdb.exe",
                "-D",
                data,
                "-U",
                "filinglens_bootstrap",
                "--pwfile",
                password_file,
                "--auth-local=scram-sha-256",
                "--auth-host=scram-sha-256",
                "--encoding=UTF8",
                "--locale=C",
            ],
            capture_output=True,
        )
        execute([python, ROOT / "scripts/create_certificate.py", home / "tls"])
        cert = (home / "tls/server.crt").as_posix().replace("'", "''")
        key = (home / "tls/server.key").as_posix().replace("'", "''")
        with (data / "postgresql.conf").open("a") as handle:
            handle.write(
                f"\nlisten_addresses = '127.0.0.1'\nport = {port}\ntimezone = 'UTC'\nssl = on\nssl_cert_file = '{cert}'\nssl_key_file = '{key}'\npassword_encryption = 'scram-sha-256'\nlog_min_error_statement = panic\n"
            )
        (data / "pg_hba.conf").write_text(
            "hostssl all all 127.0.0.1/32 scram-sha-256\nhostnossl all all 127.0.0.1/32 reject\n"
        )
    status = subprocess.run(
        [str(bin_path / "pg_ctl.exe"), "-D", str(data), "status"], capture_output=True
    )
    if status.returncode:
        execute(
            [
                bin_path / "pg_ctl.exe",
                "-D",
                data,
                "-l",
                home / "postgres.log",
                "-w",
                "start",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    execute([python, ROOT / "scripts/provision_database.py", home, port, ROOT])
    execute([python, ROOT / "scripts/model_setup.py", "--runtime", home])
    environment = dict(
        os.environ, **json.loads((home / "environment.json").read_text())
    )
    execute([python, "-m", "filinglens", "init"], env=environment)
    execute(
        [python, "-m", "filinglens", "ingest", "--file", ROOT / "fixtures/Q2.json"],
        env=environment,
    )
    (ROOT / ".local-runtime.json").write_text(
        json.dumps({"project_root": str(ROOT), "runtime": str(home)})
    )
    execute([python, ROOT / "scripts/demo.py", "prepare"], env=environment)
    print(
        "Setup complete. Generated local account credentials are in "
        + str(home / "data/credentials.json")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["setup", "run", "test", "cli", "stop", "measure"]
    )
    parser.add_argument("--runtime")
    parser.add_argument("--pg-port", type=int, default=55433)
    parser.add_argument("--app-port", type=int, default=8843)
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    home = runtime_location(args.runtime)
    if args.command == "setup":
        setup(home, args.pg_port)
        return
    settings = json.loads((home / "bootstrap.json").read_text())
    python = home / "venv/Scripts/python.exe"
    environment = dict(
        os.environ, **json.loads((home / "environment.json").read_text())
    )
    if args.command == "run":
        status = subprocess.run(
            [settings["pg_bin"] + "/pg_ctl.exe", "-D", str(home / "pgdata"), "status"],
            capture_output=True,
        )
        if status.returncode:
            execute(
                [
                    settings["pg_bin"] + "/pg_ctl.exe",
                    "-D",
                    home / "pgdata",
                    "-l",
                    home / "postgres.log",
                    "-w",
                    "start",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        print(
            f"FilingLens local experiment: https://127.0.0.1:{args.app_port}",
            flush=True,
        )
        execute(
            [
                python,
                "-m",
                "uvicorn",
                "filinglens.app:create_app",
                "--factory",
                "--no-access-log",
                "--host",
                "127.0.0.1",
                "--port",
                args.app_port,
                "--ssl-certfile",
                home / "tls/server.crt",
                "--ssl-keyfile",
                home / "tls/server.key",
            ],
            env=environment,
        )
    elif args.command == "test":
        environment["FILINGLENS_WORKER_ENABLED"] = "0"
        execute(
            [
                python,
                "-m",
                "pytest",
                "tests",
                "-q",
                "--junitxml=evidence/tests.xml",
                *args.arguments,
            ],
            env=environment,
        )
    elif args.command == "cli":
        execute([python, "-m", "filinglens", *args.arguments], env=environment)
    elif args.command == "measure":
        environment["FILINGLENS_WORKER_ENABLED"] = "0"
        execute([python, ROOT / "scripts/measure_operating.py"], env=environment)
    elif args.command == "stop":
        execute(
            [
                settings["pg_bin"] + "/pg_ctl.exe",
                "-D",
                home / "pgdata",
                "-m",
                "fast",
                "-w",
                "stop",
            ],
            capture_output=True,
        )


if __name__ == "__main__":
    main()
