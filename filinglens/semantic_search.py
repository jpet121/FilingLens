"""Local hybrid retrieval, with encrypted derived vectors and prefiltered source rights."""

import base64
import json
import re
from urllib.parse import urlsplit

from .semantic_model import encoder, EncoderUnavailable, MODEL_ID

VECTOR_FORMAT = "float16-v1"


def allows_derived_vectors(policy):
    return (
        all(policy.get(use) for use in ("embed", "index", "retain"))
        and not policy.get("revoked")
        and not policy.get("isolated")
    )


def embedding_sources(tx):
    from .research import serving_use_allowed

    return {
        policy["source_id"]
        for policy in tx.list("policy")
        if allows_derived_vectors(policy)
        and serving_use_allowed(tx, policy["source_id"], "embed")
    }


def decode_vectors(model, saved):
    return (
        model.np.frombuffer(
            base64.b64decode(saved["vectors"]),
            dtype="<f2" if saved.get("format") == VECTOR_FORMAT else "<f4",
        )
        .reshape(-1, 384)
        .astype(model.np.float32)
    )


def save_vectors(tx, source, model, matrix):
    saved = {
        "source_id": source["source_id"],
        "digest": source["digest"],
        "model": MODEL_ID,
        "format": VECTOR_FORMAT,
        "vectors": base64.b64encode(matrix.astype("<f2").tobytes()).decode("ascii"),
    }
    tx.put("semantic_embedding", source["evidence_id"], saved)
    return decode_vectors(model, saved)


def vectors(tx, source, model):
    saved = tx.get("semantic_embedding", source["evidence_id"])
    if saved and saved["digest"] == source["digest"] and saved["model"] == MODEL_ID:
        matrix = decode_vectors(model, saved)
        return (
            matrix
            if saved.get("format") == VECTOR_FORMAT
            else save_vectors(tx, source, model, matrix)
        )
    words = (source.get("content") or "").split()
    chunks = [
        " ".join(words[start : start + 120]) for start in range(0, len(words), 100)
    ]
    if not chunks:
        return None
    # Bounded inference batches; no source/question vectors survive in process caches.
    matrix = model.np.concatenate(
        [
            model.encode(chunks[start : start + 16])
            for start in range(0, len(chunks), 16)
        ]
    )
    return save_vectors(tx, source, model, matrix)


def index_sources(tx):
    model = encoder()
    permitted = embedding_sources(tx)
    count = 0
    for source in tx.list("source"):
        if source.get("content") and source["source_id"] in permitted:
            vectors(tx, source, model)
            count += 1
    return {"indexed_source_versions": count, "model": MODEL_ID}


def strict_match(source, question):
    """Hard user operators never enter spelling correction or broadening."""
    text = (source.get("content") or "").casefold()
    phrases = re.findall(r'"([^"]+)"', question)
    outside = re.sub(r'"[^"]*"', " ", question)
    if question.count('"') % 2:
        return False
    if re.search(r'"\s*"', question):
        return False
    if any(phrase.casefold() not in text for phrase in phrases):
        return False
    if any(
        re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text)
        for term in re.findall(r"(?:^|\s)-([\w]+)", outside.casefold())
    ):
        return False
    for operator, value in re.findall(r"\b([\w]+):([^\s]*)", outside):
        if not value:
            return False
        url = urlsplit(source.get("original_url") or "")
        if operator.casefold() == "site":
            host = url.hostname or ""
            if host != value.casefold() and not host.endswith("." + value.casefold()):
                return False
        elif operator.casefold() == "filetype":
            if not url.path.casefold().endswith("." + value.casefold()):
                return False
        else:
            return False
    return True


def has_strict_constraints(question):
    return bool('"' in question or re.search(r"(?:^|\s)-\w|\b\w+:", question))


def hybrid(tx, actor, question, eligible_ids, lexical_ids, understanding):
    strict = has_strict_constraints(question)
    understanding["strict_constraints"] = strict
    if strict:
        eligible_ids = [
            identity
            for identity in eligible_ids
            if strict_match(tx.get("source", identity), question)
        ]
        understanding["retrieval_stage"] = "strict_constraints"
        # A quoted phrase itself is an eligible literal match even without lexemes.
        if not eligible_ids:
            return []
    eligible = set(eligible_ids)
    lexical_ids = [identity for identity in lexical_ids if identity in eligible]
    lexical_set = set(lexical_ids)
    try:
        model = encoder()
        query_vector = model.encode([understanding["interpreted_question"]])[0]
    except EncoderUnavailable:
        understanding["notice"] = (
            "Semantic search is unavailable; showing literal matches."
        )
        return lexical_ids[:12]
    # Batch encrypted derived records and catalog metadata. Never fetch/decrypt the
    # full corpus or perform per-source policy/control reads on a cached search.
    catalog = {
        identity: (digest, source_id)
        for identity, digest, source_id in tx.connection.execute(
            "SELECT id,digest,source_id FROM source_catalog WHERE id=ANY(%s)",
            (eligible_ids,),
        ).fetchall()
    }
    permitted = embedding_sources(tx)
    saved = {
        identity: json.loads(tx.cipher.decrypt(bytes(data)))
        for identity, data in tx.connection.execute(
            "SELECT id,data FROM records WHERE kind=%s AND id=ANY(%s)",
            ("semantic_embedding", eligible_ids),
        ).fetchall()
    }
    matrices = []
    owners = []
    missing = []
    for identity in eligible_ids:
        digest, source_id = catalog[identity]
        if source_id not in permitted:
            continue
        item = saved.get(identity)
        if not item or (item["source_id"], item["digest"], item["model"]) != (
            source_id,
            digest,
            MODEL_ID,
        ):
            missing.append(identity)
            continue
        matrix = decode_vectors(model, item)
        matrices.append(matrix)
        owners.extend([identity] * len(matrix))
    for identity, data in tx.connection.execute(
        "SELECT id,data FROM records WHERE kind=%s AND id=ANY(%s)",
        ("source", missing[:64]),
    ).fetchall():
        source = json.loads(tx.cipher.decrypt(bytes(data)))
        if source["issuer_id"] not in actor["issuers"]:
            continue
        matrix = vectors(tx, source, model)
        if matrix is not None:
            matrices.append(matrix)
            owners.extend([identity] * len(matrix))
    scores = {}
    if matrices:
        matrix = model.np.concatenate(matrices)
        matrix /= model.np.linalg.norm(matrix, axis=1, keepdims=True).clip(min=1e-12)
        for identity, value in zip(owners, matrix @ query_vector):
            scores[identity] = max(scores.get(identity, -1.0), float(value))
    ranked = [
        (identity, score + (0.06 if identity in lexical_set else 0))
        for identity, score in scores.items()
        if score >= 0.34
    ]
    ranked.sort(key=lambda item: (-item[1], item[0]))
    merged = list(dict.fromkeys([identity for identity, _ in ranked] + lexical_ids))
    understanding["retrieval_stage"] = (
        "strict_constraints" if strict else "hybrid_semantic"
    )
    if len(missing) > 64:
        understanding["notice"] = (
            "Semantic indexing is incomplete. Literal matches remain available; ask the operator to finish indexing."
        )
    elif not merged:
        understanding["notice"] = (
            "There aren't many reliable matches for this search. Check spelling, use broader wording, or choose another permitted scope. Explicit filters and exact phrases were preserved."
        )
    elif not ranked:
        understanding["notice"] = (
            "Low semantic confidence. Showing literal source matches; verify relevance before using them."
        )
    return merged[:12]


def purge_source_vectors(tx, source_id):
    for saved_id, data in tx.connection.execute(
        "SELECT id,data FROM records WHERE kind=%s", ("semantic_embedding",)
    ).fetchall():
        if json.loads(tx.cipher.decrypt(bytes(data)))["source_id"] == source_id:
            tx.remove("semantic_embedding", saved_id)
