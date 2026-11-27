"""Current, entitled corpus completions and explicit issuer confirmation candidates."""

import re
from difflib import SequenceMatcher

from .contracts import instant
from .research import authorize, eligible_catalog, sensitive, Failure, terms
from .semantic_model import encoder, EncoderUnavailable
from .search_understanding import correct, EXAMPLES, intent_scores


def resolve_issuer(tx, actor, alias, at):
    if sensitive(alias):
        raise Failure(422, "SENSITIVE_INPUT_REJECTED", "alias")
    issuers = {identity: tx.get("issuer", identity) for identity in actor["issuers"]}
    issuers = {identity: issuer for identity, issuer in issuers.items() if issuer}
    aliases = [v for v in tx.list("alias") if v["issuer_id"] in issuers]

    def search_names(value):
        names = [value["alias"].casefold()]
        issuer = issuers[value["issuer_id"]]
        # A current legal name assists finding its dated canonical CIK. Keep the
        # real alias and interval in the confirmation; do not invent an alias.
        if value["alias"] == issuer["cik"]:
            names.append(issuer["legal_name"].casefold())
        return names

    original = alias.strip().casefold()
    exact = [v for v in aliases if v["alias"].casefold() == original]
    active = lambda v: instant(v["effective_from"]) <= at and (
        v["effective_until"] is None or at < instant(v["effective_until"])
    )
    matches = [v for v in exact if active(v)]
    method = "exact"
    if (
        not exact
        and not original.isdigit()
        and '"' not in original
        and ":" not in original
    ):
        available = [v for v in aliases if active(v)]
        matches = [
            v
            for v in available
            if any(name.startswith(original) for name in search_names(v))
        ]
        method = "prefix"
        if not matches and len(original) >= 3:
            scored = [
                (
                    max(
                        SequenceMatcher(None, original, name).ratio()
                        for name in search_names(v)
                    ),
                    v,
                )
                for v in available
            ]
            matches = [
                v
                for score, v in sorted(scored, key=lambda item: -item[0])
                if score >= 0.74
            ]
            method = "fuzzy"
        if not matches and len(original) >= 5:
            canonical = {
                v["issuer_id"]: v
                for v in available
                if v["alias"] == issuers[v["issuer_id"]]["cik"]
            }
            identities = sorted(canonical)
            if identities:
                try:
                    model = encoder()
                    matrix = model.encode(
                        [alias]
                        + [issuers[identity]["legal_name"] for identity in identities]
                    )
                    scores = sorted(
                        zip(identities, matrix[1:] @ matrix[0]),
                        key=lambda item: -float(item[1]),
                    )
                    if float(scores[0][1]) >= 0.50:
                        matches = [
                            canonical[identity]
                            for identity, score in scores
                            if float(score) >= max(0.50, float(scores[0][1]) - 0.08)
                        ]
                        method = "semantic"
                except EncoderUnavailable:
                    pass
    unique = {v["issuer_id"]: v for v in reversed(matches)}
    matches = list(unique.values())[:8]
    return {
        "state": (
            "ambiguous"
            if len(matches) > 1
            else (
                ("exact" if exact else "suggested")
                if matches
                else "inactive" if exact else "no_match"
            )
        ),
        "match_method": method,
        "candidates": [
            dict(
                {k: value for k, value in v.items() if k != "issuer_id"},
                issuer=issuers[v["issuer_id"]],
            )
            for v in matches
        ],
    }


def suggestions(tx, actor_id, request):
    actor = authorize(tx, actor_id)
    body = request.model_dump(exclude_none=True)
    if sensitive(body["question"]):
        raise Failure(422, "SENSITIVE_INPUT_REJECTED", "question")
    if any(identity not in actor["issuers"] for identity in body["issuer_ids"]):
        raise Failure(403, "FORBIDDEN")
    if (
        len(body["question"].strip()) < 2
        or '"' in body["question"]
        or re.search(r"\b\w+:|(?:^|\s)-\w", body["question"])
    ):
        return {"suggestions": [], "engine": "strict-or-empty"}
    # Determine finite completion topics through the authorized HMAC index, not
    # by decrypting every passage on every keystroke.
    from .semantic_search import embedding_sources

    permitted = embedding_sources(tx)
    permitted = [
        source_id
        for source_id in permitted
        if tx.get("policy", source_id).get("excerpt")
    ]
    eligible = [
        identity
        for identity, _, content in eligible_catalog(tx, actor, body)
        if content
    ]
    identities = [
        row[0]
        for row in tx.connection.execute(
            "SELECT id FROM source_catalog WHERE id=ANY(%s) AND source_id=ANY(%s)",
            (eligible, permitted),
        ).fetchall()
    ]

    def has_topic(expression):
        return bool(
            identities
            and tx.connection.execute(
                "SELECT 1 FROM search_index WHERE id=ANY(%s) AND terms @@ to_tsquery('simple',%s) LIMIT 1",
                (identities, expression),
            ).fetchone()
        )

    candidates = []
    if has_topic(terms(tx, "guidance")[0]):
        candidates += [
            "What is full-year revenue guidance?",
            "What is the risk to full-year revenue guidance?",
        ]
    if has_topic(
        terms(tx, "revenue")[0] + " & (" + " | ".join(terms(tx, "quarter months")) + ")"
    ):
        candidates += ["Compare Q2 revenue year over year"]
    if identities:
        candidates += ["Show the source timeline", "What changed?"]
    if not candidates:
        return {"suggestions": [], "engine": "eligible-corpus"}
    corrected, _ = correct(body["question"])
    scores = []
    engine = "lexical-fallback"
    try:
        by_intent = dict(intent_scores(corrected))
        scores = [0.0] * len(candidates)
        for index, text in enumerate(candidates):
            intent = (
                "risk"
                if "risk" in text
                else (
                    "guidance"
                    if "guidance" in text
                    else (
                        "financial_comparison"
                        if "Q2" in text
                        else "timeline" if "timeline" in text else "change_overview"
                    )
                )
            )
            examples = EXAMPLES[intent]
            scores[index] = by_intent[intent]
            if any(
                example.casefold().startswith(corrected.casefold())
                for example in examples
            ):
                scores[index] = 1.0
        engine = "local-semantic"
    except EncoderUnavailable:
        scores = [
            SequenceMatcher(None, corrected.casefold(), text.casefold()).ratio()
            for text in candidates
        ]
    ranked = sorted(zip(candidates, scores), key=lambda item: -item[1])
    return {
        "suggestions": [text for text, score in ranked if score >= 0.22][:5],
        "engine": engine,
    }
