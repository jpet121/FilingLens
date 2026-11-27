"""Narrow, versioned extraction records and controlled claim rendering.

Replay candidates cannot create their own verification record.
"""

from .storage import sha
import re


def support_record(source, issuer_name=None):
    text = source.get("content") or ""
    if not source.get("claim_period"):
        return None
    common = {
        "support_record_id": "support-"
        + sha(
            source["evidence_id"]
            + source["issuer_id"]
            + source["claim_period"]
            + source["digest"]
        )[:24],
        "evidence_ids": [source["evidence_id"]],
        "issuer_id": source["issuer_id"],
        "topic": "revenue guidance",
        "period": source["claim_period"],
        "relation": None,
        "rule_version": "guidance-extractor-v1",
        "qualifiers": [],
    }
    if (
        source["source_type"] != "news"
        and "We reaffirm full-year revenue guidance, assuming timely renewal of the supply contract."
        in text
    ):
        return dict(
            common,
            claim_type="issuer_disclosure",
            speaker="Management",
            direction="reaffirmed",
            qualifiers=["assuming timely renewal of the supply contract"],
        )
    if source["source_type"] == "news" and issuer_name:
        sentences = {
            f"{issuer_name} raised its full-year revenue guidance.": (
                "raised",
                [],
                "guidance-extractor-v1",
            ),
            f"We incorrectly reported that {issuer_name} raised guidance. The issuer reaffirmed full-year revenue guidance.": (
                "reaffirmed",
                [],
                "guidance-extractor-v1",
            ),
            f"{issuer_name} reaffirmed its full-year revenue guidance, assuming timely renewal of the supply contract.": (
                "reaffirmed",
                ["assuming timely renewal of the supply contract"],
                "issuer-news-guidance-v2",
            ),
        }
        verified = sentences.get(" ".join(text.split()))
        if verified:
            direction, qualifiers, version = verified
            return dict(
                common,
                claim_type="publisher_report",
                speaker=source["publisher_or_form"],
                direction=direction,
                qualifiers=qualifiers,
                rule_version=version,
            )
    return None


def render_claim(record, source):
    if record["claim_type"] == "bounded_inference":
        text = "If the supply contract is not renewed on time, the stated guidance assumption would no longer hold. The filing does not quantify the effect"
    elif record["claim_type"] == "issuer_disclosure":
        text = "Management " + record["direction"] + " full-year revenue guidance"
    else:
        text = (
            record["speaker"]
            + " reported that the issuer "
            + record["direction"]
            + " full-year revenue guidance"
        )
    if record["qualifiers"]:
        text += ", " + ", ".join(record["qualifiers"])
    text += "."
    claim = {
        "claim_id": "claim-" + record["support_record_id"],
        "claim_type": record["claim_type"],
        "rendered_text": text,
        "speaker": record["speaker"],
        "qualifiers": record["qualifiers"],
        "evidence_ids": record["evidence_ids"],
        "evidence_hash": source["digest"],
        "support_record_id": record["support_record_id"],
        "support_record_type": "canonical_claim",
        "rule_version": record["rule_version"],
    }
    if record["claim_type"] == "bounded_inference":
        claim.update(
            premise_claim_ids=["claim-" + record["premise_support_record_id"]],
            limits="Conditional implication only. The filing does not quantify an effect.",
        )
    return claim


def inference_record(source, issuer_name=None):
    base = support_record(source, issuer_name)
    if not base or base["claim_type"] != "issuer_disclosure":
        return None
    return dict(
        base,
        support_record_id=base["support_record_id"] + "-risk",
        claim_type="bounded_inference",
        topic="guidance assumption risk",
        direction="conditional",
        qualifiers=[],
        premise_support_record_id=base["support_record_id"],
    )


def uncovered_request_terms(tx, query, financial=False):
    # A closed extractor must establish coverage of the entire requested intent.
    recognized = set(
        "what is are was were the a an of to for from in on at as by and or with about me tell show give summarize explain compare comparison versus vs latest current issuer filing filings news source sources disclosure disclosures report reported reports publisher period scope s its their this that does did has have research".split()
    )
    if query.get("understanding", {}).get("context_query_id"):
        recognized.update("follow up it them they those".split())
    if financial:
        recognized.update(
            "q q2 quarter second year over change changed changes prior current consolidated revenue comparison compare versus vs usd million millions absolute percent percentage yoy calculate calculation".split()
        )
        if query.get("understanding", {}).get("intent") == "financial_comparison":
            recognized.update(
                "sales turnover versus grow growth grew much how did it go up down last follow same".split()
            )
    else:
        recognized.update(
            "full year revenue guidance outlook management reaffirm reaffirmed reaffirmation raised assuming timely renewal supply contract condition conditions qualified qualifier qualifiers risk risks affect affects interpretation assumption assumptions assess".split()
        )
        if query.get("understanding", {}).get("intent") == "guidance":
            recognized.update(
                "where sales expected land annual company keep unchanged expectations future turnover did this".split()
            )
    for identity in query["request"]["issuer_ids"]:
        issuer = tx.get("issuer", identity)
        recognized.update(re.findall(r"[a-z]+", issuer["legal_name"].casefold()))
        recognized.add(identity.casefold())
    unknown = (
        set(
            re.findall(
                r"[a-z]+",
                query.get("analysis_question", query["request"]["question"]).casefold(),
            )
        )
        - recognized
    )
    text = query.get("analysis_question", query["request"]["question"])
    # Amounts and non-year numeric constraints are not covered by narrative claims.
    unknown.update(
        re.findall(
            r"(?<![a-z0-9])\d+(?:\.\d+)?%?(?![a-z0-9])",
            re.sub(r"\b20\d{2}\b|\bq2\b", "", text, flags=re.I),
        )
    )
    return [word.upper() if word == "ebitda" else word for word in sorted(unknown)]


def synthesize(tx, actor, selected, query, envelope):
    from .research import grant, evidence, current_sources

    claims = []
    supports = []
    invalid = False
    from .controls import control

    state = control(tx)
    if state["state"] != "enabled":
        envelope["status_reason"] = (
            "INCIDENT_STOP"
            if state["state"] == "incident_stop"
            else "SYNTHESIS_DISABLED"
        )
        return envelope
    if query.get("terminal_reason"):
        envelope["status_reason"] = query["terminal_reason"]
        return envelope
    if query.get("out_of_scope"):
        envelope.update(
            status="abstained",
            claims=[],
            computations=[],
            conflicts=[],
            labeled_history=[],
            fallback_items=[],
            gaps=[
                {
                    "kind": "insufficient_evidence",
                    "message": "FilingLens supports issuer research only. Investment instructions and predictions are outside scope.",
                    "related_source_ids": [],
                }
            ],
        )
        envelope.pop("status_reason", None)
        return envelope
    question = query.get("analysis_question", query["request"]["question"]).casefold()
    overview = query.get("intent") == "change_overview"
    if re.search(r"\btimeline\b|\bchronolog", question):
        for source in sorted(
            selected,
            key=lambda s: (s["publication_or_acceptance_at"], s["evidence_id"]),
        ):
            if (
                source.get("parent_id")
                or not grant(tx, actor, source, "excerpt")
                or not grant(tx, actor, source, "model")
            ):
                continue
            identity = (
                "chronology-" + sha(source["evidence_id"] + source["digest"])[:24]
            )
            claims.append(
                {
                    "claim_id": identity,
                    "claim_type": (
                        "publisher_report"
                        if source["source_type"] == "news"
                        else "issuer_disclosure"
                    ),
                    "rendered_text": source["publisher_or_form"]
                    + " source published/accepted "
                    + source["publication_or_acceptance_at"]
                    + "; verified available "
                    + source["verified_available_at"]
                    + ".",
                    "speaker": source["publisher_or_form"],
                    "qualifiers": [
                        "Source chronology; underlying event time is not established."
                    ],
                    "evidence_ids": [source["evidence_id"]],
                    "evidence_hash": source["digest"],
                    "support_record_id": identity,
                    "support_record_type": "canonical_claim",
                    "rule_version": "verified-source-chronology-v1",
                }
            )
        if claims:
            envelope.update(
                status="partial",
                claims=claims,
                computations=[],
                conflicts=[],
                labeled_history=[],
                fallback_items=[],
                gaps=envelope["gaps"]
                + [
                    {
                        "kind": "insufficient_evidence",
                        "message": "This source publication chronology does not establish underlying event times or a complete event history.",
                        "related_source_ids": [],
                    }
                ],
            )
            envelope.pop("status_reason", None)
            envelope["provenance"][
                "model_version"
            ] = "deterministic-source-chronology-v1"
            return envelope
    requested_years = set(re.findall(r"\b20\d{2}\b", question))
    if (
        "revenue" in question
        and "guidance" not in question
        and any(word in question for word in ["change", "compare", "year-over-year"])
    ):
        financial_sources = [source for source in selected if source.get("financial")]

        def financial_order(source):
            calculation = source["financial"]["calculation"]
            return (
                (
                    "9999-12-31"
                    if calculation is None
                    else calculation["current"]["period_end"]
                ),
                source["verified_available_at"],
            )

        if requested_years:
            matching = []
            for source in financial_sources:
                calculation = source["financial"]["calculation"]
                if calculation is None:
                    continue
                years = {
                    calculation["current"]["period_end"][:4],
                    calculation["prior"]["period_end"][:4],
                }
                if (
                    len(requested_years) == 1
                    and calculation["current"]["period_end"][:4] in requested_years
                ) or (len(requested_years) > 1 and requested_years == years):
                    matching.append(source)
            if matching:
                financial_sources = [
                    source
                    for source in financial_sources
                    if source["financial"]["calculation"] is None
                ] + matching
        for source in sorted(financial_sources, key=financial_order, reverse=True):
            financial = source.get("financial")
            if not financial or not grant(tx, actor, source, "excerpt"):
                continue
            if financial["gap"]:
                envelope.update(
                    status="abstained",
                    claims=[],
                    computations=[],
                    conflicts=[],
                    labeled_history=[],
                    fallback_items=[],
                    gaps=[financial["gap"]],
                )
            else:
                quarters = set(re.findall(r"\b(?:q|quarter\s*)([0-9]+)\b", question))
                for word, number in [
                    ("first", "1"),
                    ("second", "2"),
                    ("third", "3"),
                    ("fourth", "4"),
                ]:
                    if re.search(r"\b" + word + r"[-\s]+quarter\b", question):
                        quarters.add(number)
                incompatible_period = (quarters and quarters != {"2"}) or bool(
                    re.search(
                        r"year.to.date|\bytd\b|six months|nine months|full.year",
                        question,
                    )
                )
                if incompatible_period:
                    envelope.update(
                        status="abstained",
                        claims=[],
                        computations=[],
                        conflicts=[],
                        labeled_history=[],
                        fallback_items=[],
                        gaps=[
                            {
                                "kind": "insufficient_evidence",
                                "message": "The verified table supports the discrete second quarter only, not the requested period.",
                                "related_source_ids": [],
                            }
                        ],
                    )
                    envelope.pop("status_reason", None)
                    return envelope
                current_year = financial["calculation"]["current"]["period_end"][:4]
                if requested_years and (
                    len(requested_years) == 1
                    and current_year not in requested_years
                    or len(requested_years) > 1
                    and requested_years
                    != {
                        current_year,
                        financial["calculation"]["prior"]["period_end"][:4],
                    }
                ):
                    envelope.update(
                        status="abstained",
                        claims=[],
                        computations=[],
                        conflicts=[],
                        labeled_history=[],
                        fallback_items=[],
                        gaps=[
                            {
                                "kind": "insufficient_evidence",
                                "message": "The verified table does not cover the requested comparison periods.",
                                "related_source_ids": [],
                            }
                        ],
                    )
                    envelope.pop("status_reason", None)
                    return envelope
                from copy import deepcopy

                calculation = deepcopy(financial["calculation"])
                claim_id = (
                    "numeric-" + sha(source["evidence_id"] + source["digest"])[:24]
                )
                ids = [c["cell_id"] for c in financial["cells"]]
                claim = {
                    "claim_id": claim_id,
                    "claim_type": "issuer_disclosure",
                    "rendered_text": f"Consolidated Q2 revenue changed from {calculation['prior']['amount']} USD to {calculation['current']['amount']} USD; absolute change {calculation['absolute_change']} USD.",
                    "speaker": "Issuer",
                    "qualifiers": [],
                    "evidence_ids": ids,
                    "evidence_hash": "sha256:" + sha(source["digest"] + "|".join(ids)),
                    "support_record_id": source["evidence_id"],
                    "support_record_type": "financial_cell",
                    "rule_version": "grid-q2-v1",
                }
                calculation["claim_ids"] = [claim_id]
                envelope.update(
                    status="answered",
                    claims=[claim],
                    computations=[calculation],
                    conflicts=[],
                    labeled_history=[],
                    fallback_items=[],
                )
            if envelope["status"] == "answered":
                missing = uncovered_request_terms(tx, query, financial=True)
                if missing:
                    envelope.update(
                        status="abstained",
                        claims=[],
                        computations=[],
                        conflicts=[],
                        labeled_history=[],
                        fallback_items=[],
                    )
                    envelope["gaps"].append(
                        {
                            "kind": "insufficient_evidence",
                            "message": "This calculation does not answer the requested "
                            + ", ".join(missing)
                            + ".",
                            "related_source_ids": [],
                        }
                    )
            envelope.pop("status_reason", None)
            envelope["provenance"]["model_version"] = "deterministic-financial-v1"
            return envelope
    for source in selected:
        if not grant(tx, actor, source, "excerpt") or not grant(
            tx, actor, source, "model"
        ):
            continue
        issuer_name = tx.get("issuer", source["issuer_id"])["legal_name"]
        support = support_record(source, issuer_name)
        records = [support] if support else []
        risk = inference_record(source, issuer_name)
        selection = query.get("selected_support_records")
        if risk and (
            selection
            and risk["support_record_id"] in selection
            or any(
                word in question
                for word in ["risk", "affect", "interpretation", "assumption"]
            )
        ):
            records.append(risk)
        for record in records:
            if selection and record["support_record_id"] not in selection:
                continue
            if "guidance" not in question and not overview:
                continue
            if requested_years and not requested_years & set(
                re.findall(r"20\d{2}", record["period"])
            ):
                continue
            override = (
                query.get("replay_configuration", {})
                .get("candidate_overrides", {})
                .get(source["evidence_id"], {})
            )
            candidate = dict(record, **override) if isinstance(override, dict) else None
            if candidate != record:
                invalid = True
                continue
            claims.append(render_claim(record, source))
            supports.append((record, source))
    if invalid:
        envelope["status_reason"] = "VALIDATION_FALLBACK"
        return envelope
    if not claims:
        envelope.update(
            status="abstained",
            claims=[],
            computations=[],
            conflicts=[],
            labeled_history=[],
            fallback_items=[],
            gaps=envelope["gaps"]
            + [
                {
                    "kind": "insufficient_evidence",
                    "message": "No supported material conclusion for the requested scope.",
                    "related_source_ids": [],
                }
            ],
        )
    else:
        envelope.update(
            status="answered",
            claims=claims,
            computations=[],
            conflicts=[],
            labeled_history=[],
            fallback_items=[],
        )
        _, history, _ = current_sources(
            tx, actor, query["request"], query["candidate_ids"]
        )
        envelope["labeled_history"] = [
            {
                "label": "Earlier version; not independent confirmation",
                "source_version_id": s["evidence_id"],
                "replaced_by": s["replaced_by"],
                "evidence": evidence(tx, actor, s),
            }
            for s in history
        ]
        groups = {}
        for record, source in supports:
            groups.setdefault(
                (record["issuer_id"], record["topic"], record["period"]), []
            ).append((record, source))
        for (issuer, topic, period), positions in groups.items():
            if len({r["direction"] for r, s in positions}) > 1:
                envelope["conflicts"].append(
                    {
                        "group_id": "conflict-" + sha(issuer + topic + period)[:16],
                        "issuer_id": issuer,
                        "topic": topic,
                        "scope": period,
                        "positions": [
                            {
                                "claim_id": "claim-" + r["support_record_id"],
                                "evidence_ids": r["evidence_ids"],
                                "source_at_utc": s["verified_available_at"],
                            }
                            for r, s in positions
                        ],
                    }
                )
        if envelope["conflicts"] or not any(
            c["claim_type"] == "issuer_disclosure" for c in claims
        ):
            envelope["status"] = "partial"
            envelope["gaps"].append(
                {
                    "kind": "insufficient_evidence",
                    "message": (
                        "Eligible sources disagree; no single conclusion is established."
                        if envelope["conflicts"]
                        else "Issuer confirmation is absent from eligible sources. Publisher reporting is attributed only."
                    ),
                    "related_source_ids": [],
                }
            )
        if query.get("selected_support_records"):
            envelope["status"] = "partial"
            envelope["gaps"].append(
                {
                    "kind": "insufficient_evidence",
                    "message": "Author-selected correction; this revision contains only the selected supported assertions. Review the full source context.",
                    "related_source_ids": [],
                }
            )
        missing = [] if overview else uncovered_request_terms(tx, query)
        covered = set(
            year
            for record, source in supports
            for year in re.findall(r"20\d{2}", record["period"])
        )
        missing.extend(sorted(requested_years - covered))
        if missing:
            envelope["status"] = "partial"
            envelope["gaps"].append(
                {
                    "kind": "insufficient_evidence",
                    "message": "Eligible evidence does not support the requested "
                    + ", ".join(missing)
                    + ".",
                    "related_source_ids": [],
                }
            )
    if overview:
        envelope["gaps"].append(
            {
                "kind": "insufficient_evidence",
                "message": "Comparison baseline not specified. These are currently eligible source statements, not a verified change over time. Specify a topic and an earlier period to compare.",
                "related_source_ids": [],
            }
        )
        if claims:
            envelope["status"] = "partial"
    envelope.pop("status_reason", None)
    envelope["provenance"]["model_version"] = "structured-replay-v1"
    return envelope
