"""PostgreSQL transactions and encrypted application records."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets

from cryptography.fernet import Fernet
import psycopg
from psycopg import sql


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def uid() -> str:
    return secrets.token_hex(16)


def sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@dataclass
class Config:
    home: Path
    dsn: str
    schema: str

    @classmethod
    def environment(cls):
        schema = os.environ.get("FILINGLENS_SCHEMA", "filinglens")
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", schema):
            raise ValueError("Invalid schema")
        dsn = os.environ.get("FILINGLENS_DSN")
        if os.environ.get("FILINGLENS_DSN_FILE"):
            if dsn:
                raise ValueError("Configure one database secret source")
            dsn = Path(os.environ["FILINGLENS_DSN_FILE"]).read_text(encoding="utf-8").strip()
        return cls(
            Path(os.environ.get("FILINGLENS_HOME", ".runtime")),
            dsn or (
                "host=127.0.0.1 port=55432 dbname=filinglens user=filinglens sslmode=require"
            ),
            schema,
        )


class Store:
    def __init__(self, config: Config):
        self.config = config

    def _connect(self):
        # Retry only connection establishment, before any transaction or action exists.
        # A failed PostgreSQL child startup must not consume its default minute-long wait.
        try:
            return psycopg.connect(self.config.dsn, connect_timeout=2)
        except psycopg.OperationalError:
            return psycopg.connect(self.config.dsn, connect_timeout=2)

    @contextmanager
    def transaction(self):
        with self._connect() as connection:
            connection.execute("SET TIME ZONE 'UTC'")
            connection.execute(
                sql.SQL("SET search_path TO {}").format(
                    sql.Identifier(self.config.schema)
                )
            )
            connection.execute(
                "SELECT pg_advisory_xact_lock(hashtext(%s))", (self.config.schema,)
            )
            yield Transaction(
                connection,
                Fernet((self.config.home / "data.key").read_bytes()),
                self.config.home,
            )

    def initialize(self):
        self.config.home.mkdir(parents=True, exist_ok=True)
        key = self.config.home / "data.key"
        if not key.exists():
            with key.open("xb") as handle:
                handle.write(Fernet.generate_key())
            try:
                key.chmod(0o600)
            except OSError:
                pass
        external = self.config.home / "external"
        external.mkdir(exist_ok=True)
        (external / "controls.log").touch(exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                    sql.Identifier(self.config.schema)
                )
            )
            connection.execute(
                sql.SQL("SET search_path TO {}").format(
                    sql.Identifier(self.config.schema)
                )
            )
            connection.execute("""CREATE TABLE IF NOT EXISTS records (
                kind text NOT NULL, id text NOT NULL, data bytea NOT NULL,
                PRIMARY KEY(kind,id))""")
            connection.execute("""CREATE TABLE IF NOT EXISTS search_index (
                id text PRIMARY KEY, terms tsvector NOT NULL)""")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS search_terms ON search_index USING gin(terms)"
            )
            connection.execute("""CREATE TABLE IF NOT EXISTS source_catalog (
                id text PRIMARY KEY, issuer_id text NOT NULL,source_id text NOT NULL,source_type text NOT NULL,
                available_at timestamptz,public_at timestamptz NOT NULL,successor_at timestamptz,
                has_content boolean NOT NULL,digest text NOT NULL,parent_id text)""")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS source_eligibility ON source_catalog(issuer_id,source_type,available_at)"
            )


class Transaction:
    def __init__(self, connection, cipher, home):
        self.connection = connection
        self.cipher = cipher
        self.home = home
        self.policy_cache = {}

    def get(self, kind, identity, default=None):
        if kind == "policy" and identity in self.policy_cache:
            return self.policy_cache[identity]
        row = self.connection.execute(
            "SELECT data FROM records WHERE kind=%s AND id=%s", (kind, identity)
        ).fetchone()
        result = json.loads(self.cipher.decrypt(bytes(row[0]))) if row else default
        if kind == "policy":
            self.policy_cache[identity] = result
        return result

    def list(self, kind):
        rows = self.connection.execute(
            "SELECT data FROM records WHERE kind=%s ORDER BY id", (kind,)
        ).fetchall()
        return [json.loads(self.cipher.decrypt(bytes(row[0]))) for row in rows]

    def put(self, kind, identity, value):
        data = self.cipher.encrypt(json.dumps(value, ensure_ascii=False).encode())
        self.connection.execute(
            """INSERT INTO records(kind,id,data) VALUES (%s,%s,%s)
            ON CONFLICT(kind,id) DO UPDATE SET data=excluded.data""",
            (kind, identity, data),
        )
        if kind == "policy":
            self.policy_cache[identity] = value

    def remove(self, kind, identity):
        self.connection.execute(
            "DELETE FROM records WHERE kind=%s AND id=%s", (kind, identity)
        )

    def audit(self, actor, action, outcome="success", scope="local", trace=None):
        identity = uid()
        self.put(
            "audit",
            identity,
            {
                "event_id": identity,
                "at": now(),
                "actor_id": actor,
                "action": action,
                "scope": scope,
                "outcome": outcome,
                "trace_id": trace or uid(),
                "config_versions": {"application": "0.1.0", "policy": "local-v1"},
            },
        )


def password_record(password, iterations=200000):
    salt = secrets.token_hex(16)
    return {
        "salt": salt,
        "iterations": iterations,
        "hash": hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), iterations
        ).hex(),
    }


def check_password(password, record):
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(record["salt"]), record.get("iterations", 200000)
    ).hex()
    return secrets.compare_digest(actual, record["hash"])
