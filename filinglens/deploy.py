"""Trusted-host operator bootstrap and deployment checks. Never seeds demo data."""

import argparse
import json
import os
import csv
import subprocess
from pathlib import Path
import sys
from typing import Literal

from pydantic import Field

from .contracts import Closed, UniverseConfiguration
from .deployment import Deployment, DeploymentError, readiness
from .storage import Config, Store, password_record, sha


class Account(Closed):
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$")
    role: Literal["analyst", "supervisor", "operator", "compliance", "owner"]
    scope: str = Field(min_length=1, max_length=64)
    password_file: str
    oidc_subject: str | None = Field(default=None, min_length=1, max_length=255)
    oidc_issuer: str | None = Field(default=None, min_length=1, max_length=2048)


class Bootstrap(Closed):
    accounts: list[Account] = Field(min_length=5, max_length=1000)
    universe: UniverseConfiguration
    source_ids: list[str] = Field(min_length=1, max_length=50)


class AccountUpdates(Closed):
    accounts: list[Account] = Field(min_length=1, max_length=1000)


def prepare_accounts(accounts):
    prepared = []
    for account in accounts:
        password = Path(account.password_file).read_text(encoding="utf-8").strip()
        if not 16 <= len(password) <= 256:
            raise DeploymentError("STRONG_PRIVATE_PASSWORD_FILE_REQUIRED")
        if bool(account.oidc_issuer) != bool(account.oidc_subject):
            raise DeploymentError("DISTINCT_OIDC_ISSUER_SUBJECT_BINDINGS_REQUIRED")
        prepared.append(dict(account.model_dump(exclude={"password_file"}), password=password_record(password, iterations=600000)))
    return prepared


def update_accounts(store, manifest):
    from .ledger import append_event
    candidates = prepare_accounts(manifest.accounts)
    if len({a["id"] for a in candidates}) != len(candidates):
        raise DeploymentError("DISTINCT_ACCOUNTS_REQUIRED")
    with store.transaction() as tx:
        actors = {a["id"]: a for a in tx.list("user")}
        created = {a["id"] for a in candidates if a["id"] not in actors}
        for candidate in candidates:
            old = actors.get(candidate["id"], {})
            candidate.update(active=True, issuers=old.get("issuers", []) if candidate["role"] in {"analyst", "supervisor"} else [])
            actors[candidate["id"]] = candidate
        bindings = [(a.get("oidc_issuer"), a["oidc_subject"]) for a in actors.values() if a.get("oidc_subject")]
        if len(set(bindings)) != len(bindings):
            raise DeploymentError("DISTINCT_OIDC_ISSUER_SUBJECT_BINDINGS_REQUIRED")
        for candidate in candidates:
            append_event(tx, {"kind": "account", "actor_id": candidate["id"], "changes": candidate, "create": candidate["id"] in created})
            tx.put("user", candidate["id"], candidate)
        tx.audit("host-operator", "accounts_configured")
    return {"updated_accounts": len(candidates), "fresh_sign_in_required": True}


def initialize(store, manifest):
    from .administration import import_universe
    users = []
    bindings = [(a.oidc_issuer, a.oidc_subject) for a in manifest.accounts if a.oidc_subject]
    if len(bindings) != len(set(bindings)) or any(bool(a.oidc_issuer) != bool(a.oidc_subject) for a in manifest.accounts):
        raise DeploymentError("DISTINCT_OIDC_ISSUER_SUBJECT_BINDINGS_REQUIRED")
    if len({a.id for a in manifest.accounts}) != len(manifest.accounts) or {a.role for a in manifest.accounts} != {"analyst", "supervisor", "operator", "compliance", "owner"}:
        raise DeploymentError("DISTINCT_ACCOUNTS_AND_ROLES_REQUIRED")
    if len(set(manifest.source_ids)) != len(manifest.source_ids) or any(not name or len(name) > 128 for name in manifest.source_ids):
        raise DeploymentError("INVALID_SOURCE_IDENTITIES")
    users = [dict(account, active=True, issuers=[]) for account in prepare_accounts(manifest.accounts)]
    home = store.config.home
    if home.exists() and any(home.iterdir()) and not (home / "data.key").is_file():
        raise DeploymentError("PRIVATE_HOME_NOT_EMPTY")
    home.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        identity = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"], text=True).strip()
        sid = next(csv.reader([identity]))[1]
        subprocess.run(["icacls", str(home), "/inheritance:r", "/grant:r", "*" + sid + ":(OI)(CI)F",
                        "/grant:r", "*S-1-5-18:(OI)(CI)F"], check=True, capture_output=True)
    else:
        home.chmod(0o700)
    store.initialize()
    with store.transaction() as tx:
        if tx.list("user") or tx.list("source") or tx.list("policy") or tx.get("configuration", "deployment"):
            raise DeploymentError("BOOTSTRAP_NOT_EMPTY")
        for user in users:
            tx.put("user", user["id"], user)
        for name in manifest.source_ids:
            policy = {k: False for k in ["metadata", "excerpt", "index", "retain", "model", "embed", "revoked", "isolated", "hold"]}
            tx.put("policy", name, dict(policy, source_id=name, version=1))
        compliance = next(user["id"] for user in users if user["role"] == "compliance")
        import_universe(tx, manifest.universe, compliance)
        tx.put("configuration", "deployment", {"profile": "operator", "manifest_hash": sha(manifest.model_dump_json())})
        tx.audit("host-operator", "operator_bootstrap")
    return {"initialized": True, "accounts": len(users), "source_rights": "deny_by_default", "demo_data": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "accounts", "check"])
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    deployment = Deployment.environment()
    if not deployment.production:
        raise DeploymentError("PRODUCTION_PROFILE_REQUIRED")
    store = Store(Config.environment())
    if args.command == "init":
        if not args.file:
            parser.error("--file is required")
        result = initialize(store, Bootstrap.model_validate_json(args.file.read_bytes()))
    elif args.command == "accounts":
        if not args.file:
            parser.error("--file is required")
        deployment.validate_runtime(store)
        result = update_accounts(store, AccountUpdates.model_validate_json(args.file.read_bytes()))
    else:
        deployment.validate_runtime(store)
        result = {"configuration": "valid", "serving_ready": readiness(store), "application_acceptance": "operator_evidence_required"}
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except DeploymentError as error:
        print(json.dumps({"error_code": str(error)}), file=sys.stderr)
        raise SystemExit(1)
    except Exception as error:
        print(json.dumps({"error_code": "DEPLOYMENT_COMMAND_FAILED", "category": type(error).__name__}), file=sys.stderr)
        raise SystemExit(1)
