"""Interpret wording without granting permissions or manufacturing source facts."""

import re
import threading
from difflib import get_close_matches

from .semantic_model import encoder, EncoderUnavailable, MODEL_ID

EXAMPLES = {
    "guidance": [
        "What is the full-year revenue guidance?",
        "Where are sales expected to land this year?",
        "Did the company keep its annual outlook unchanged?",
        "Management's expectations for future turnover and sales outlook",
    ],
    "risk": [
        "What is the risk to full-year revenue guidance?",
        "What if the supply agreement is not renewed on time?",
        "Which assumption could undermine management's sales outlook?",
    ],
    "financial_comparison": [
        "Compare Q2 revenue year over year",
        "Second quarter sales versus the same quarter last year",
        "How much did quarterly turnover grow?",
    ],
    "timeline": [
        "Show the source timeline",
        "Put the publications in chronological order",
        "When did the filings and news become available?",
    ],
    "change_overview": [
        "What changed?",
        "Any updates?",
        "What is new with this company?",
    ],
}
_prototype_lock = threading.Lock()
_prototype_vectors = None

VOCABULARY = set(
    "revenue guidance outlook sales turnover supply contract renewal risk quarter second compare comparison chronological timeline assumptions reaffirmed unchanged management full annual year financial manufacturing ransomware production".split()
)


def correct(question):
    corrections = []
    # Quoted/operator syntax, identifiers and numbers are never spell-corrected.
    if '"' in question or re.search(r"\b\w+:|(?:^|\s)-\w", question):
        return question, corrections

    def replace(match):
        word = match.group()
        choices = get_close_matches(word.casefold(), VOCABULARY, n=2, cutoff=0.84)
        if len(word) >= 5 and word.casefold() not in VOCABULARY and len(choices) == 1:
            corrections.append(word + " → " + choices[0])
            return choices[0]
        return word

    return re.sub(r"\b[a-zA-Z]+\b", replace, question), corrections


def intent_scores(question):
    global _prototype_vectors
    model = encoder()
    labels = [intent for intent, examples in EXAMPLES.items() for _ in examples]
    with _prototype_lock:
        if _prototype_vectors is None:
            _prototype_vectors = model.encode(
                [text for examples in EXAMPLES.values() for text in examples]
            )
    similarities = _prototype_vectors @ model.encode([question])[0]
    return sorted(
        (
            (
                intent,
                max(
                    float(value)
                    for label, value in zip(labels, similarities)
                    if label == intent
                ),
            )
            for intent in EXAMPLES
        ),
        key=lambda item: item[1],
        reverse=True,
    )


def understand(question, as_of_utc):
    original = question
    question, corrections = correct(question)
    interpreted = question
    intent = "evidence_search"
    engine = "lexical-fallback"
    confidence = "low"
    try:
        scores = intent_scores(question)
        engine = MODEL_ID
        if scores[0][1] >= 0.48:
            intent = scores[0][0]
            confidence = "high" if scores[0][1] >= 0.65 else "medium"
    except EncoderUnavailable:
        pass
    if intent == "guidance":
        years = re.findall(r"\b20\d{2}\b", question)
        year = (
            years[0]
            if len(set(years)) == 1
            else as_of_utc[:4] if re.search(r"\bthis year\b", question, re.I) else ""
        )
        # Add retrieval vocabulary; never replace the user's constraints/aspects.
        interpreted = "Full-year revenue guidance " + year + "; " + question
    elif intent == "financial_comparison":
        interpreted = "Compare revenue year-over-year; " + question
    elif intent == "risk":
        interpreted = "Risk to full-year revenue guidance; " + question
    elif intent == "timeline":
        interpreted = "Source publication chronology; " + question
    return {
        "original_question": original,
        "interpreted_question": interpreted,
        "intent": intent,
        "engine": engine,
        "confidence": confidence,
        "corrections": corrections,
        "expansions": (
            ["revenue", "guidance", "outlook"] if intent == "guidance" else []
        ),
        "retrieval_stage": "expanded_lexical" if interpreted != original else "lexical",
    }
