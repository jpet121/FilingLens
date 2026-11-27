"""Frozen Decimal scoring; software rehearsal never becomes a pilot outcome."""

from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
import json

from .research import Failure
from .storage import sha, uid


def number(value):
    if not isinstance(value, str):
        raise Failure(422, "VALIDATION_ERROR")
    result = Decimal(value)
    if not result.is_finite():
        raise Failure(422, "VALIDATION_ERROR")
    return result


def median(values):
    if not values:
        return None
    ordered = sorted(values)
    middle = len(values) // 2
    return (
        ordered[middle]
        if len(values) % 2
        else (ordered[middle - 1] + ordered[middle]) / 2
    )


def measure(
    identity, value, unit, verdict, numerator=None, denominator=None, reason=None
):
    return {
        "metric_id": identity,
        "value": None if value is None else str(value),
        "unit": unit,
        "numerator": numerator,
        "denominator": denominator,
        "verdict": verdict,
        "reason": (
            None if reason is None else {"code": "EVIDENCE_STATUS", "message": reason}
        ),
    }


def overall(measures):
    verdicts = {m["verdict"] for m in measures}
    return (
        "missed"
        if "missed" in verdicts
        else "unverified" if "unverified" in verdicts else "met"
    )


def percentage(value):
    if value is None:
        return None
    if isinstance(value, Fraction):
        with localcontext() as context:
            context.prec = 60
            value = Decimal(value.numerator) / Decimal(value.denominator)
    return value.quantize(Decimal(".01"), rounding=ROUND_HALF_EVEN)


def ev06(payload):
    rows = payload["assignments"]
    if len({r["id"] for r in rows}) != len(rows):
        raise Failure(422, "VALIDATION_ERROR")
    primary = []
    sensitivity = []
    failures = 0
    invalid_manual = []
    for row in rows:
        manual = (
            None if row.get("manual_minutes") is None else number(row["manual_minutes"])
        )
        assisted = (
            None
            if row.get("assisted_minutes") is None
            else number(row["assisted_minutes"])
        )
        valid_manual = (
            manual is not None
            and 0 < manual <= 20
            and not row.get("manual_timed_out", False)
        )
        missing_assisted = (
            assisted is None
            or assisted < 0
            or assisted > 20
            or row.get("assisted_timed_out", False)
        )
        if missing_assisted:
            failures += 1
        if not valid_manual:
            invalid_manual.append(
                {
                    "id": row["id"],
                    "reason": row.get(
                        "missing_reason", "Invalid or absent manual comparator"
                    ),
                }
            )
            continue
        reduction = (
            Fraction(100)
            * (Fraction(manual) - Fraction(20 if missing_assisted else assisted))
            / Fraction(manual)
        )
        sensitivity.append(reduction)
        if not missing_assisted:
            primary.append(reduction)
    main_exact = median(primary)
    sensitivity_exact = median(sensitivity) if not invalid_manual and rows else None
    main = percentage(main_exact)
    sensitive = percentage(sensitivity_exact)
    measures = [
        measure(
            "time_primary",
            main,
            "percent",
            (
                "unverified"
                if main_exact is None
                else "met" if main_exact >= 30 else "missed"
            ),
            len(primary),
            len(rows),
            (
                "UNMEASURED: no completed eligible pairs"
                if main is None
                else "Threshold uses the exact unrounded ratio; displayed percentages are rounded."
            ),
        ),
        measure(
            "time_sensitivity",
            sensitive,
            "percent",
            (
                "unverified"
                if sensitivity_exact is None
                else "met" if sensitivity_exact >= 30 else "missed"
            ),
            len(sensitivity),
            len(rows),
            (
                "Invalid or absent manual comparator; full sensitivity is unverified"
                if invalid_manual
                else "UNMEASURED: empty assignments" if not rows else None
            ),
        ),
        measure("assisted_failures", failures, "tasks", "met", failures, len(rows)),
    ]
    scored = [r for r in rows if type(r.get("brief_complete")) is bool]
    complete = sum(r["brief_complete"] for r in scored)
    ratio = (
        Decimal(100) * complete / len(rows)
        if rows and len(scored) == len(rows)
        else None
    )
    measures.append(
        measure(
            "first_review_complete",
            percentage(ratio),
            "percent",
            "unverified" if ratio is None else "met" if ratio >= 90 else "missed",
            complete,
            len(rows),
        )
    )
    corrections = [
        (r.get("manual_corrections"), r.get("assisted_corrections")) for r in rows
    ]
    if rows and all(
        type(a) is int and type(b) is int and a >= 0 and b >= 0 for a, b in corrections
    ):
        a = median([Decimal(a) for a, b in corrections])
        b = median([Decimal(b) for a, b in corrections])
        measures.append(
            measure(
                "median_correction_difference",
                b - a,
                "corrections",
                "met" if b <= a else "missed",
            )
        )
    else:
        measures.append(
            measure("median_correction_difference", None, "corrections", "unverified")
        )
    return measures, {
        "assigned": len(rows),
        "completed": len(primary),
        "invalid_manual": invalid_manual,
        "exact_primary_ratio": None if main_exact is None else str(main_exact),
        "exact_sensitivity_ratio": (
            None if sensitivity_exact is None else str(sensitivity_exact)
        ),
        "raw_assignments": rows,
        "general_time_saving_claim": False,
        "claim_note": "Fixture scoring is not observed pilot benefit; missing or failed sensitivity also withholds a general claim.",
    }


def score_arm(arm):
    if arm is None:
        return None
    ratings = arm.get("ratings")
    if (
        not isinstance(ratings, list)
        or len(ratings) != 2
        or any(
            not isinstance(row, list)
            or len(row) != 4
            or any(type(v) is not int or not 0 <= v <= 2 for v in row)
            for row in ratings
        )
    ):
        raise Failure(422, "VALIDATION_ERROR")
    if type(arm.get("critical")) is not bool:
        raise Failure(422, "VALIDATION_ERROR")
    if arm["critical"]:
        return Decimal(0)
    if ratings[0] != ratings[1]:
        adjudication = arm.get("adjudication")
        if (
            not isinstance(adjudication, list)
            or len(adjudication) != 4
            or any(type(v) is not int or not 0 <= v <= 2 for v in adjudication)
        ):
            return None
        return Decimal(sum(adjudication))
    return Decimal(sum(ratings[0]))


def ev07(payload):
    rows = payload["assignments"]
    if len({r["id"] for r in rows}) != len(rows):
        raise Failure(422, "VALIDATION_ERROR")
    pairs = []
    sensitivity = []
    critical = 0
    brokers = {}
    for row in rows:
        manual, assisted = score_arm(row.get("manual")), score_arm(row.get("assisted"))
        critical += int(bool(row.get("assisted") and row["assisted"]["critical"]))
        if manual is not None and assisted is not None:
            pairs.append((manual, assisted))
            brokers.setdefault(row["broker_id"], []).append(assisted - manual)
        sensitivity.append(
            (
                manual if manual is not None else Decimal(0),
                assisted if assisted is not None else Decimal(0),
            )
        )
    mean = lambda values: sum(values, Decimal(0)) / len(values) if values else None
    gain = percentage(mean([a - m for m, a in pairs]))
    assisted_mean = percentage(mean([a for m, a in pairs]))
    allocation = {
        r["broker_id"]: sum(x["broker_id"] == r["broker_id"] for x in rows)
        for r in rows
    }
    complete = (
        len(rows) == 24
        and len(pairs) == 24
        and len(allocation) == 6
        and set(allocation.values()) == {4}
    )
    measures = [
        measure(
            "paired_gain",
            gain,
            "rubric_points",
            "unverified" if gain is None else "met" if gain >= 1 else "missed",
            len(pairs),
            len(rows),
        ),
        measure(
            "assisted_mean",
            assisted_mean,
            "rubric_points",
            (
                "unverified"
                if assisted_mean is None
                else "met" if assisted_mean >= 6 else "missed"
            ),
        ),
        measure(
            "assisted_critical_errors",
            critical,
            "rationales",
            "met" if critical == 0 else "missed",
            critical,
            len(rows),
        ),
        measure(
            "complete_matched_pairs",
            len(pairs),
            "pairs",
            "met" if complete else "unverified",
            len(pairs),
            len(rows),
            (
                None
                if complete
                else "All 24 pairs, four per each of six brokers, must be completed and adjudicated."
            ),
        ),
        measure(
            "all_assigned_gain",
            percentage(mean([a - m for m, a in sensitivity])),
            "rubric_points",
            "met",
            len(rows),
            len(rows),
        ),
    ]
    return measures, {
        "assigned_pairs": len(rows),
        "completed_pairs": len(pairs),
        "raw_ratings": rows,
        "per_broker_gain": {k: str(percentage(mean(v))) for k, v in brokers.items()},
        "all_assigned_scores": [[str(m), str(a)] for m, a in sensitivity],
        "improvement_claim": False,
        "claim_note": "Fixture scoring cannot establish broker improvement; incomplete pairs and critical errors withhold acceptance.",
    }


OPERATING_TARGETS = {
    "search_p95_seconds": ("2", "max", "seconds"),
    "answer_p95_seconds": ("12", "max", "seconds"),
    "deadline_seconds": ("15", "max", "seconds"),
    "request_spend_usd": ("0.05", "max", "USD"),
    "monthly_spend_usd": ("100", "max", "USD"),
    "freshness_percent": ("95", "min", "percent"),
    "fully_operational_percent": ("99.5", "min", "percent"),
    "rpo_hours": ("24", "max", "hours"),
    "rto_hours": ("4", "max", "hours"),
    "source_requests_per_second": ("5", "max", "requests/second"),
    "fallback_success_percent": ("100", "min", "percent"),
    "policy_violations": ("0", "max", "events"),
    "poll_interval_minutes": ("15", "max", "minutes"),
    "input_characters": ("2000", "max", "characters"),
    "evidence_passages": ("12", "max", "passages"),
    "input_tokens": ("8000", "max", "tokens"),
    "output_tokens": ("1200", "max", "tokens"),
    "accessibility_findings": ("0", "max", "findings"),
}


def operating(payload):
    manifest = payload.get("manifest", {})
    needed = [
        "host",
        "policy",
        "staffed_window",
        "browser_versions",
        "documents",
        "concurrent_users",
        "screen_reader_evidence_ref",
        "metric_methods",
    ]
    missing = [key for key in needed if not manifest.get(key)]
    if manifest.get("documents") != 15000 or manifest.get("concurrent_users") != 5:
        missing.append("declared_workload")
    if not all(manifest.get("browser_versions", {}).get(b) for b in ["Chrome", "Edge"]):
        missing.append("browser_versions")
    measures = []
    absent = []
    metrics = payload.get("metrics", {})
    out = payload.get("out_of_scope", {})
    for identity, (bound, direction, unit) in OPERATING_TARGETS.items():
        if out.get(identity):
            measures.append(
                measure(identity, None, unit, "out_of_scope", reason=out[identity])
            )
            continue
        row = metrics.get(identity, {})
        value = None if row.get("value") is None else number(row["value"])
        proof = (
            row.get("evidence_ref")
            and type(row.get("denominator")) is int
            and row["denominator"] > 0
        )
        if value is None:
            verdict = "unverified"
        elif value < 0:
            raise Failure(422, "VALIDATION_ERROR")
        elif value > Decimal(bound) if direction == "max" else value < Decimal(bound):
            verdict = "missed"
        else:
            verdict = "met" if proof and not missing else "unverified"
        if value is None or not proof:
            absent.append(identity)
        measures.append(
            measure(
                identity,
                value,
                unit,
                verdict,
                denominator=row.get("denominator"),
                reason=(
                    "Missing applicable value, denominator or evidence."
                    if value is None or not proof
                    else (
                        "Host, policy, staffed period, browser or workload evidence incomplete."
                        if missing
                        else None
                    )
                ),
            )
        )
    measures.append(
        measure(
            "manifest_completeness",
            None if missing else "1",
            "manifest",
            "unverified" if missing else "met",
            reason=", ".join(missing) if missing else None,
        )
    )
    return measures, {
        "report_complete": not missing and not absent,
        "missing_manifest_fields": missing,
        "missing_applicable_metrics": absent,
        "raw_metrics": metrics,
        "target_attainment": overall(measures),
        "acceptance_note": "Report completeness and target attainment are separate. Fixture telemetry is not firm operating evidence.",
    }


def evaluate(payload):
    kind = payload["kind"]
    if payload.get("mode", "fixture") not in ["fixture", "observed"]:
        raise Failure(422, "VALIDATION_ERROR")
    if kind == "EV-06":
        measures, details = ev06(payload)
    elif kind == "EV-07":
        measures, details = ev07(payload)
    elif kind == "AC-035":
        measures, details = operating(payload)
    else:
        raise Failure(422, "VALIDATION_ERROR", "kind")
    manifest_hash = "sha256:" + sha(json.dumps(payload, sort_keys=True))
    report = {
        "report_id": uid(),
        "gate_id": kind,
        "scope": (
            "portfolio" if payload.get("mode", "fixture") == "fixture" else "pilot_exit"
        ),
        "mode": payload.get("mode", "fixture"),
        "manifest_hash": manifest_hash,
        "report_state": (
            "available"
            if payload.get("assignments") or payload.get("metrics")
            else "unmeasured"
        ),
        "gate_verdict": overall(measures),
        "measures": measures,
        "evidence_refs": [manifest_hash],
    }
    if report["mode"] == "observed":
        report["gate_verdict"] = (
            "missed" if report["gate_verdict"] == "missed" else "unverified"
        )
        details["authenticity"] = (
            "Observed input retained; signed independent scoring and firm acceptance are not established."
        )
    return {"report": report, "details": details}
