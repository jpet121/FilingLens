"""Two-phase query execution: reserve, replay boundary, then current-state serving."""

from decimal import Decimal, InvalidOperation, localcontext
import re
import time

from .controls import control, record_validation
from .research import Failure, authorize, grant, project_query, run_query
from .storage import now, uid
from .contracts import instant
from pydantic import TypeAdapter, ValidationError
from .wire import QueryResponse


def money(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d+)?", value):
        raise Failure(422, "VALIDATION_ERROR")
    return Decimal(value)


def budget(tx):
    period = now()[:7]
    existing = tx.get("budget", "monthly")
    if existing and existing["period"] != period:
        tx.put("budget_history", existing["period"], existing)
        existing = None
    return existing or {
        "period": period,
        "tariff_version": "replay-v1",
        "mode": "fixture",
        "reserved_usd": "0.00",
        "settled_usd": "0.00",
        "monthly_cap_usd": "100.00",
        "request_cap_usd": "0.05",
    }


def money_text(value):
    if value == 0:
        return "0.00"
    text = format(value, "f")
    if "." not in text:
        return text + ".00"
    whole, fraction = text.split(".")
    return whole + "." + fraction.ljust(2, "0")


def execute_query(store, actor_id, body, key, session_binding=None):
    with localcontext() as context:
        context.prec = 128
        return execute_precise_query(store, actor_id, body, key, session_binding)


def execute_precise_query(store, actor_id, body, key, session_binding=None):
    started = time.monotonic()
    with store.transaction() as tx:
        query, fresh = run_query(tx, actor_id, body, key, session_binding)
    if not fresh:
        while query["run_state"] == "pending" and time.monotonic() - started < 15:
            time.sleep(0.02)
            with store.transaction() as tx:
                query = tx.get("query", query["query_id"])
        with store.transaction() as tx:
            actor = authorize(tx, actor_id)
            if query["run_state"] == "pending":
                # A crashed process must not leave a permanently pending idempotency receipt.
                # Unknown reservations remain held until the recovery operator reconciles them.
                query.update(
                    run_state="complete",
                    terminal_reason="DEADLINE_EXCEEDED",
                    terminal_status="search_only",
                )
                tx.put("query", query["query_id"], query)
                tx.audit(
                    actor_id, "query_terminal", "search_only", trace=query["query_id"]
                )
            return project_query(tx, actor, query)
    configuration = query["replay_configuration"]
    attempts = configuration.get(
        "attempts", [{"status": "ok", "reserve_usd": "0.00", "actual_usd": "0.00"}]
    )
    reason = None
    if not attempts:
        reason = "PROVIDER_UNAVAILABLE"
    total = Decimal("0")
    for index, spec in enumerate(attempts[:2]):
        with store.transaction() as tx:
            actor = authorize(tx, actor_id)
            state = control(tx)
            if state["state"] != "enabled":
                reason = (
                    "INCIDENT_STOP"
                    if state["state"] == "incident_stop"
                    else "SYNTHESIS_DISABLED"
                )
                break
            if query.get("out_of_scope") or not query["candidate_ids"]:
                break
            permitted = []
            for identity in query["candidate_ids"]:
                source = tx.get("source", identity)
                if grant(tx, actor, source, "model"):
                    permitted.append(source)
            if not permitted:
                reason = "PROVIDER_UNAVAILABLE"
                break
            reserve = money(spec.get("reserve_usd", "0.00"))
            actual = money(spec.get("actual_usd", "0.00"))
            if actual > reserve:
                raise Failure(422, "VALIDATION_ERROR")
            current = budget(tx)
            if total + reserve > Decimal("0.05") or Decimal(
                current["settled_usd"]
            ) + Decimal(current["reserved_usd"]) + reserve > Decimal("100"):
                reason = "BUDGET_EXHAUSTED"
                break
            tokens = spec.get("input_tokens")
            if tokens is None:
                tokens = sum(len((s["content"] or "").encode()) for s in permitted) + 64
            if (
                type(tokens) is not int
                or tokens < 0
                or tokens > 8000
                or len(permitted) > 12
            ):
                reason = "BUDGET_EXHAUSTED"
                break
            attempt_id = uid()
            current["reserved_usd"] = money_text(
                Decimal(current["reserved_usd"]) + reserve
            )
            tx.put("budget", "monthly", current)
            attempt = {
                "attempt_id": attempt_id,
                "query_id": query["query_id"],
                "attempt": index + 1,
                "status": "reserved",
                "reserved_usd": money_text(reserve),
                "actual_usd": "0.00",
                "input_tokens": tokens,
                "visible_output_tokens": 0,
                "reasoning_tokens": 0,
                "tariff_version": "replay-v1",
                "period": current["period"],
                "mode": "fixture",
                "evidence_ids": [s["evidence_id"] for s in permitted],
                "payload_fields": [
                    "issuer_ids",
                    "as_of_utc",
                    "intent",
                    "evidence_spans",
                ],
                "at": now(),
            }
            tx.put("attempt", attempt_id, attempt)
            tx.audit(actor_id, "provider_reserved", "reserved", trace=query["query_id"])
        # Only a local replay transport exists. Never send raw questions to a provider.
        # Reserve serialization/current-rights checks inside the single 15-second user-visible budget.
        remaining = max(0, 14.5 - (time.monotonic() - started))
        delay = spec.get("delay_seconds", 0)
        if not isinstance(delay, (int, float)) or delay < 0:
            delay = 15
        timed_out = delay >= remaining
        time.sleep(min(delay, remaining))
        elapsed = time.monotonic() - started
        output = spec.get("visible_output_tokens", 0)
        reasoning = spec.get("reasoning_tokens", 0)
        over_output = (
            type(output) is not int
            or type(reasoning) is not int
            or output < 0
            or reasoning < 0
            or output + reasoning > 1200
        )
        with store.transaction() as tx:
            current = budget(tx)
            historic = current["period"] != attempt["period"]
            if historic:
                current = tx.get("budget_history", attempt["period"])
            current["reserved_usd"] = money_text(
                Decimal(current["reserved_usd"]) - reserve
            )
            current["settled_usd"] = money_text(
                Decimal(current["settled_usd"]) + actual
            )
            tx.put(
                "budget_history" if historic else "budget",
                attempt["period"] if historic else "monthly",
                current,
            )
            attempt.update(
                status=(
                    "deadline"
                    if timed_out or elapsed >= 15
                    else spec.get("status", "invalid")
                ),
                actual_usd=money_text(actual),
                visible_output_tokens=output,
                reasoning_tokens=reasoning,
                elapsed_seconds=str(elapsed),
            )
            from .ledger import append_event

            append_event(tx, {"kind": "charge", "attempt": attempt})
            tx.put("attempt", attempt_id, attempt)
            tx.audit(
                actor_id, "provider_attempt", attempt["status"], trace=query["query_id"]
            )
        total += actual
        if timed_out or elapsed >= 15:
            reason = "DEADLINE_EXCEEDED"
            break
        if over_output:
            reason = "VALIDATION_FALLBACK"
            break
        status = spec.get("status", "invalid")
        if status == "ok":
            break
        if status == "transient" and index == 0 and len(attempts) > 1:
            continue
        reason = (
            "VALIDATION_FALLBACK" if status == "invalid" else "PROVIDER_UNAVAILABLE"
        )
        break
    with store.transaction() as tx:
        actor = authorize(tx, actor_id)
        persisted = tx.get("query", query["query_id"])
        if persisted["run_state"] == "complete":
            return project_query(tx, actor, persisted)
        query["terminal_reason"] = reason
        query["run_state"] = "complete"
        query["elapsed_seconds"] = str(time.monotonic() - started)
        result = project_query(tx, actor, query)
        try:
            TypeAdapter(QueryResponse).validate_python(result)
        except ValidationError:
            query["terminal_reason"] = "VALIDATION_FALLBACK"
            result = project_query(tx, actor, query)
        record_validation(tx, query, result)
        result = project_query(tx, actor, query)
        query["terminal_status"] = result["status"]
        tx.put("query", query["query_id"], query)
        tx.audit(actor_id, "query_terminal", result["status"], trace=query["query_id"])
        return result
