import argparse
import json
import secrets
import sys
from pathlib import Path

from .storage import Config, Store, password_record, now, check_password
from .contracts import SourceRecord, ReplayConfiguration
from .research import ingest
from .worker import enqueue, work
from .financial import parse_financial
from .ledger import policy_change
from .research import Failure
from .recovery import backup, restore
from .proofs import initialize_keys, context, import_receipts
from .evaluations import evaluate
from .evaluation_runner import run_manifest
from .load_fixture import prepare
from .administration import cleanup, record_incident, remove_account, import_universe
from .contracts import UniverseConfiguration
from .demo_runner import DemoFailure


def main():
    parser = argparse.ArgumentParser(prog="filinglens")
    parser.add_argument(
        "command",
        choices=[
            "init",
            "ingest",
            "enqueue",
            "work",
            "replay",
            "parse",
            "policy",
            "backup",
            "restore",
            "proof-context",
            "proof-import",
            "evaluate",
            "eval-run",
            "load-fixture",
            "cleanup",
            "record-incident",
            "remove-account",
            "import-universe",
            "seed-demo",
            "prepare-demo",
            "demo-preflight",
            "index-search",
        ],
    )
    parser.add_argument("--file", type=Path)
    parser.add_argument("--at")
    parser.add_argument("--actor")
    parser.add_argument("--password-file", type=Path)
    parser.add_argument("--documents", type=int)
    parser.add_argument("--new-run", action="store_true")
    parser.add_argument("--url")
    parser.add_argument("--ca-file", type=Path)
    parser.add_argument(
        "--archive", choices=["full", "reduced", "before-correction"], default="full"
    )
    args = parser.parse_args()
    from .deployment import Deployment
    if Deployment.environment().production and args.command in {
        "init", "seed-demo", "prepare-demo", "demo-preflight", "load-fixture", "replay", "enqueue", "work"
    }:
        raise Failure(403, "DEMO_COMMAND_DISABLED")
    config = Config.environment()
    store = Store(config)
    if args.command == "index-search":
        from .research import authorize
        from .semantic_search import index_sources

        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            authorize(tx, actor["id"], ("operator",))
            result = index_sources(tx)
            tx.audit(actor["id"], "semantic_index_completed")
        print(json.dumps(result))
        return
    if args.command in ["seed-demo", "prepare-demo", "demo-preflight"]:
        from .demo_data import seed_demo
        from .research import authorize

        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            authorize(tx, actor["id"], ("compliance",))
            result = (
                seed_demo(tx, actor["id"]) if args.command != "demo-preflight" else None
            )
            current = tx.get("configuration", "demo_workflows")
        if args.command == "seed-demo":
            print(json.dumps(result))
            return
        if args.command == "prepare-demo" and current and not args.new_run:
            print(json.dumps(current))
            return
        from .demo_runner import (
            prepare_workflows,
            publish_workflows,
            PreparedRun,
            preflight,
        )

        credentials = json.loads((config.home / "credentials.json").read_text(encoding="utf-8"))
        if args.url:
            import ssl
            from urllib.parse import urlsplit
            import httpx

            url = urlsplit(args.url)
            if (
                url.scheme != "https"
                or url.hostname not in ["127.0.0.1", "localhost"]
                or url.username
                or url.password
                or url.path not in ["", "/"]
                or url.query
                or url.fragment
            ):
                raise Failure(422, "LOCAL_DEMO_HTTPS_REQUIRED")
            tls_context = ssl.create_default_context(
                cafile=str(args.ca_file or config.home.parent / "tls/server.crt")
            )
            factory = lambda: httpx.Client(
                base_url=args.url.rstrip("/"),
                verify=tls_context,
                timeout=20,
                trust_env=False,
            )
        else:
            import os
            from fastapi.testclient import TestClient
            from .app import create_app

            os.environ["FILINGLENS_WORKER_ENABLED"] = "0"
            factory = lambda: TestClient(
                create_app(), base_url="https://demo-rehearsal.local"
            )
        if args.command == "prepare-demo":
            payload = prepare_workflows(factory, credentials)
            with store.transaction() as tx:
                result = publish_workflows(
                    tx, actor["id"], PreparedRun.model_validate(payload)
                )
        else:
            result = preflight(factory, credentials)
            result["transport"] = (
                "verified loopback HTTPS"
                if args.url
                else "in-process real HTTP handlers"
            )
            private = config.home / "demo"
            private.mkdir(exist_ok=True)
            (private / "preflight-latest.json").write_text(
                json.dumps(result, indent=2), encoding="utf-8"
            )
        print(json.dumps(result))
        if args.command == "demo-preflight" and result["verdict"] != "READY":
            raise SystemExit(2)
        return
    if args.command == "import-universe":
        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not actor["active"]
                or actor["role"] != "compliance"
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            result = import_universe(
                tx,
                UniverseConfiguration.model_validate_json(args.file.read_bytes()),
                actor["id"],
            )
        print(json.dumps(result))
        return
    if args.command in ["cleanup", "record-incident", "remove-account"]:
        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not actor["active"]
                or actor["role"] != "operator"
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            if args.command == "cleanup":
                result = cleanup(tx, args.at or now())
            elif args.command == "record-incident":
                result = record_incident(
                    tx, json.loads(args.file.read_text(encoding="utf-8")), actor["id"]
                )
            else:
                result = remove_account(
                    tx, json.loads(args.file.read_text(encoding="utf-8")), actor["id"]
                )
        print(json.dumps(result))
        return
    if args.command == "load-fixture":
        with store.transaction() as tx:
            result = prepare(tx, args.documents)
        print(json.dumps(result))
        return
    if args.command == "eval-run":
        print(json.dumps(run_manifest(store, json.loads(args.file.read_text(encoding="utf-8")))))
        return
    if args.command == "evaluate":
        payload = json.loads(args.file.read_text(encoding="utf-8"))
        result = evaluate(payload)
        with store.transaction() as tx:
            tx.put("report", result["report"]["report_id"], result["report"])
            tx.put(
                "evaluation_detail",
                result["report"]["report_id"],
                {"input": payload, "details": result["details"]},
            )
            tx.audit(
                "evaluation-runner",
                "evaluation_scored",
                result["report"]["gate_verdict"],
            )
        print(json.dumps(result))
        return
    if args.command in ["proof-context", "proof-import"]:
        with store.transaction() as tx:
            result = (
                context(tx)
                if args.command == "proof-context"
                else import_receipts(tx, json.loads(args.file.read_text(encoding="utf-8")))
            )
        print(json.dumps(result))
        return
    if args.command in ["backup", "restore"]:
        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not actor["active"]
                or actor["role"] != "operator"
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            result = (
                backup(tx, args.file, config.schema)
                if args.command == "backup"
                else None
            )
        if args.command == "restore":
            result = restore(store, args.file, args.actor)
        print(json.dumps(result))
        return
    if args.command == "policy":
        with store.transaction() as tx:
            actor = tx.get("user", args.actor)
            if (
                not actor
                or not actor["active"]
                or actor["role"] != "compliance"
                or not args.password_file
                or not check_password(
                    args.password_file.read_text(encoding="utf-8").strip(), actor["password"]
                )
            ):
                raise Failure(403, "FORBIDDEN")
            result = policy_change(tx, json.loads(args.file.read_text(encoding="utf-8")), actor["id"])
        print(json.dumps(result))
        return
    if args.command == "parse":
        print(json.dumps(parse_financial(args.file.read_bytes())))
        return
    if args.command == "replay":
        with store.transaction() as tx:
            payload = ReplayConfiguration.model_validate_json(
                args.file.read_bytes()
            ).model_dump()
            carried = payload.get("carried_fixture_spend_usd")
            if carried is not None:
                from .runner import budget, money, money_text
                from .storage import uid

                current = budget(tx)
                amount = money(carried)
                if (
                    amount > 100
                    or current["settled_usd"] != "0.00"
                    or tx.list("attempt")
                ):
                    raise Failure(409, "STATE_CONFLICT")
                receipt = {
                    "attempt_id": uid(),
                    "query_id": "fixture-opening-balance",
                    "attempt": 0,
                    "status": "ok",
                    "reserved_usd": "0.00",
                    "actual_usd": money_text(amount),
                    "input_tokens": 0,
                    "visible_output_tokens": 0,
                    "reasoning_tokens": 0,
                    "tariff_version": "replay-v1",
                    "period": current["period"],
                    "mode": "fixture",
                    "evidence_ids": [],
                    "payload_fields": [],
                    "at": now(),
                    "elapsed_seconds": "0",
                }
                from .ledger import append_event

                append_event(tx, {"kind": "charge", "attempt": receipt})
                tx.put("attempt", receipt["attempt_id"], receipt)
                current["settled_usd"] = money_text(amount)
                tx.put("budget", "monthly", current)
            tx.put("configuration", "replay", payload)
            tx.audit("local-admin", "replay_configured")
        print(json.dumps({"configured": True, "mode": "replay"}))
        return
    if args.command in ["enqueue", "work"]:
        with store.transaction() as tx:
            result = (
                enqueue(tx, json.loads(args.file.read_text(encoding="utf-8")))
                if args.command == "enqueue"
                else work(tx, args.at or now())
            )
        print(json.dumps(result))
        return
    if args.command == "ingest":
        if args.file is None:
            parser.error("--file is required")
        with store.transaction() as tx:
            record = SourceRecord.model_validate_json(args.file.read_bytes())
            saved = ingest(tx, record)
        print(
            json.dumps({"evidence_id": saved["evidence_id"], "digest": saved["digest"]})
        )
        return
    store.initialize()
    initialize_keys(config.home)
    credentials = {}
    with store.transaction() as tx:
        for name, role in [
            ("analyst", "analyst"),
            ("analyst2", "analyst"),
            ("analyst3", "analyst"),
            ("analyst4", "analyst"),
            ("analyst5", "analyst"),
            ("supervisor", "supervisor"),
            ("supervisor2", "supervisor"),
            ("operator", "operator"),
            ("compliance", "compliance"),
            ("owner", "owner"),
            ("outsider", "analyst"),
        ]:
            if tx.get("user", name):
                continue
            password = secrets.token_urlsafe(18)
            credentials[name] = password
            tx.put(
                "user",
                name,
                {
                    "id": name,
                    "role": role,
                    "active": True,
                    "scope": "outside" if name == "outsider" else "desk",
                    "issuers": (
                        []
                        if name in ["operator", "compliance", "owner", "outsider"]
                        else ["alder", "alpine"]
                    ),
                    "password": password_record(password),
                },
            )
        tx.audit("local-admin", "initialize")
        for identity, cik, name in [
            ("alder", "0000123456", "Alder Systems"),
            ("alpine", "0000654321", "Alpine Systems"),
        ]:
            tx.put(
                "issuer",
                identity,
                {"issuer_id": identity, "cik": cik, "legal_name": name},
            )
            for alias in [
                cik,
                name,
                "SYS",
                "ALD" if identity == "alder" else "ALP",
                "OLD",
            ]:
                tx.put(
                    "alias",
                    identity + "/" + alias,
                    {
                        "issuer_id": identity,
                        "alias": alias,
                        "effective_from": "2000-01-01T00:00:00Z",
                        "effective_until": (
                            "2020-01-01T00:00:00Z" if alias == "OLD" else None
                        ),
                    },
                )
        for source_id in ["edgar", "news"]:
            if not tx.get("policy", source_id):
                tx.put(
                    "policy",
                    source_id,
                    {
                        "source_id": source_id,
                        "metadata": True,
                        "excerpt": True,
                        "index": True,
                        "retain": True,
                        "model": True,
                        "embed": True,
                        "revoked": False,
                        "isolated": False,
                        "version": 1,
                    },
                )
        for identity in ["F1", "N1", "N2"]:
            if identity == "N2" and args.archive == "before-correction":
                continue
            if not tx.get("source", identity):
                record = SourceRecord.model_validate_json(
                    (
                        Path(__file__).resolve().parent.parent
                        / "fixtures"
                        / f"{identity}.json"
                    ).read_bytes()
                )
                if identity == "N1" and args.archive == "reduced":
                    record.content = None
                ingest(tx, record)
    if credentials:
        path = config.home / "credentials.json"
        prior = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        path.write_text(json.dumps(dict(prior, **credentials), indent=2))
    print(
        "Initialized local experimental accounts. Credentials are in the protected runtime directory."
    )


if __name__ == "__main__":
    try:
        main()
    except DemoFailure as failure:
        # DemoFailure contains only authored diagnostics and public HTTP error codes.
        print(
            json.dumps({"error_code": "DEMO_BLOCKED", "detail": str(failure)}),
            file=sys.stderr,
        )
        raise SystemExit(1)
    except Failure as failure:
        print(
            json.dumps({"error_code": failure.code, "field": failure.field}),
            file=sys.stderr,
        )
        raise SystemExit(1)
    except Exception as error:
        print(
            json.dumps(
                {"error_code": "COMMAND_FAILED", "category": type(error).__name__}
            ),
            file=sys.stderr,
        )
        raise SystemExit(1)
