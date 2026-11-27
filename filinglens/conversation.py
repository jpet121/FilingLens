"""Compose referential wording without rewriting literal search constraints."""

import re
from .contracts import instant

PROTECTED = re.compile(r'("[^"]*"|\b[\w]+:[^\s]*|(?:^|\s)-[\w]+)')


def replace_soft_periods(text, pattern):
    # Quoted literals, operators and exclusions remain byte-for-byte unchanged.
    parts = PROTECTED.split(text)
    return "".join(
        part if index % 2 else re.sub(pattern, "", part, flags=re.I)
        for index, part in enumerate(parts)
    )


def compose_followup(previous, question, as_of_utc):
    soft_question = " ".join(PROTECTED.split(question)[::2])
    if re.search(r"\blast year\b", soft_question, re.I):
        previous = replace_soft_periods(previous, r"\b20\d{2}\b")
        prefix = str(int(as_of_utc[:4]) - 1) + " "
    elif re.search(r"\blast quarter\b", soft_question, re.I):
        date = instant(as_of_utc)
        quarter = (date.month - 1) // 3
        year = date.year if quarter else date.year - 1
        previous = replace_soft_periods(
            previous,
            r"\bq[1-4]\b|\b20\d{2}\b|\b(?:first|second|third|fourth)\s+quarter\b",
        )
        prefix = f"Q{quarter or 4} {year} "
    else:
        replacements = []
        if re.search(r"\b20\d{2}\b", soft_question):
            replacements.append(r"\b20\d{2}\b")
        if re.search(
            r"\bq[1-4]\b|\b(?:first|second|third|fourth)\s+quarter\b",
            soft_question,
            re.I,
        ):
            replacements.append(
                r"\bq[1-4]\b|\b(?:first|second|third|fourth)\s+quarter\b"
            )
        if replacements:
            previous = replace_soft_periods(previous, "|".join(replacements))
        prefix = "Follow up "
    # Whitespace, rather than punctuation, separates a terminal operator value.
    return previous + "\n" + prefix + question
