"""Bootstrap only: create a password-protected unprivileged application role and database."""

import json
from pathlib import Path
import sys

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

home = Path(sys.argv[1])
port = int(sys.argv[2])
root = Path(sys.argv[3])
settings = json.loads((home / "bootstrap.json").read_text())
connection = make_conninfo(
    host="127.0.0.1",
    port=port,
    dbname="postgres",
    user="filinglens_bootstrap",
    password=settings["bootstrap_password"],
    sslmode="verify-full",
    sslrootcert=str(home / "tls/server.crt"),
)
with psycopg.connect(connection, autocommit=True) as database:
    if not database.execute(
        "SELECT 1 FROM pg_roles WHERE rolname='filinglens_app'"
    ).fetchone():
        database.execute(
            sql.SQL(
                "CREATE ROLE filinglens_app LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION"
            ).format(sql.Literal(settings["application_password"]))
        )
    if not database.execute(
        "SELECT 1 FROM pg_database WHERE datname='filinglens'"
    ).fetchone():
        database.execute("CREATE DATABASE filinglens OWNER filinglens_app")
dsn = make_conninfo(
    host="127.0.0.1",
    port=port,
    dbname="filinglens",
    user="filinglens_app",
    password=settings["application_password"],
    sslmode="verify-full",
    sslrootcert=str(home / "tls/server.crt"),
)
environment = {
    "FILINGLENS_HOME": str(home / "data"),
    "FILINGLENS_SCHEMA": "filinglens",
    "FILINGLENS_DSN": dsn,
    "FILINGLENS_TEST_DSN": dsn,
    "FILINGLENS_WORKER_ENABLED": "1",
    "FILINGLENS_CONTACT": "local-demo@invalid",
}
(home / "environment.json").write_text(json.dumps(environment, indent=2))
with psycopg.connect(dsn) as database:
    role = database.execute(
        "SELECT rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname=current_user"
    ).fetchone()
    secure = database.execute(
        "SELECT ssl,version,cipher FROM pg_stat_ssl WHERE pid=pg_backend_pid()"
    ).fetchone()
    version = database.execute("SELECT version()").fetchone()[0]
receipt = {
    "postgresql": version,
    "application_role": {
        "superuser": role[0],
        "createdb": role[1],
        "createrole": role[2],
    },
    "database_transport": {
        "tls": secure[0],
        "version": secure[1],
        "cipher": secure[2],
        "client_verification": "verify-full",
    },
    "persistent_payloads": "Fernet authenticated encryption; keys remain outside database snapshots",
    "volume_encryption": "UNVERIFIED; no full-host encryption certification is claimed",
    "hosting": "Loopback local experiment only; no external deployment or release",
}
(root / "evidence/setup-security.json").write_text(json.dumps(receipt, indent=2))
