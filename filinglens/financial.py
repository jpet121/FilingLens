"""Conservative table-grid extraction and exact decimal comparison."""

from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
from hashlib import sha256
from html.parser import HTMLParser
import re
from typing import Any


class TableReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None
        self.text = []
        self.caption = False
        self.nested = False
        self.outside_text = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "sup" and self.cell is not None:
            self.cell["footnote_marker"] = True
        if tag == "table":
            if self.table is not None:
                self.nested = True
            else:
                self.table = {
                    "caption": "",
                    "rows": [],
                    "text": [],
                    "preceding_context": " ".join(self.outside_text),
                }
                self.outside_text = []
        elif tag == "caption":
            self.caption = True
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ["th", "td"] and self.row is not None:
            self.cell = {
                "text": "",
                "header": tag == "th",
                "rowspan": attrs.get("rowspan", "1"),
                "colspan": attrs.get("colspan", "1"),
            }

    def handle_data(self, data):
        self.text.append(data)
        if self.table is not None:
            self.table["text"].append(data)
        else:
            self.outside_text.append(data)
        if self.cell is not None:
            self.cell["text"] += data
        if self.caption and self.table is not None:
            self.table["caption"] += data

    def handle_endtag(self, tag):
        if tag in ["td", "th"] and self.cell is not None:
            self.cell["text"] = " ".join(self.cell["text"].split())
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.table["rows"].append(self.row)
            self.row = None
        elif tag == "caption":
            self.caption = False
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None


def grid(rows):
    expanded = {}
    for r, row in enumerate(rows):
        c = 0
        for cell in row:
            while (r, c) in expanded:
                c += 1
            rs, cs = int(cell["rowspan"]), int(cell["colspan"])
            if not 1 <= rs <= 20 or not 1 <= cs <= 40:
                raise ValueError("Unsupported span")
            for dr in range(rs):
                for dc in range(cs):
                    if (r + dr, c + dc) in expanded:
                        raise ValueError("Overlapping cells")
                    expanded[r + dr, c + dc] = cell
            c += cs
    return expanded


def compare(current, prior):
    for field in ["unit", "currency", "basis", "scale"]:
        if current[field] != prior[field]:
            raise ValueError("Incompatible context")
    a_start, a_end = date.fromisoformat(current["period_start"]), date.fromisoformat(
        current["period_end"]
    )
    b_start, b_end = date.fromisoformat(prior["period_start"]), date.fromisoformat(
        prior["period_end"]
    )
    if (a_start.month, a_start.day, a_end.month, a_end.day) != (
        b_start.month,
        b_start.day,
        b_end.month,
        b_end.day,
    ) or a_end.year != b_end.year + 1:
        raise ValueError("Incompatible periods")
    current_amount, prior_amount = Decimal(current["amount"]), Decimal(prior["amount"])
    delta = current_amount - prior_amount
    percent = (
        None
        if prior_amount == 0
        else str(
            (delta / prior_amount * 100).quantize(
                Decimal(".01"), rounding=ROUND_HALF_EVEN
            )
        )
    )
    return {
        "claim_ids": [],
        "metric": "Consolidated Q2 revenue",
        "current": current,
        "prior": prior,
        "absolute_change": format(delta, "f"),
        "percent_change": percent,
        "percentage_omitted_reason": "ZERO_PRIOR" if prior_amount == 0 else None,
        "formula": "current - prior; (current - prior) / prior × 100",
        "rounding": "Decimal; percentage 2 places ROUND_HALF_EVEN",
    }


def parse_financial(raw: bytes):
    with localcontext() as context:
        context.prec = 128
        return parse_precise_financial(raw)


def parse_precise_financial(raw: bytes):
    reader = TableReader()
    reader.feed(raw.decode("utf-8"))
    text = " ".join(reader.text)
    result: dict[str, Any] = {"cells": [], "calculation": None, "gap": None}

    def gap(kind, message):
        return dict(
            result, gap={"kind": kind, "message": message, "related_source_ids": []}
        )

    notes = re.findall(r"\bFootnotes?\s*:\s*([^.!?]*(?:[.!?]|$))", text, re.I)
    if any(
        note.strip().rstrip(".").casefold() != "none applicable" for note in notes
    ) or re.search(
        r"not comparable|conflicting footnote|different basis|excludes consolidated",
        text,
        re.I,
    ):
        return gap(
            "conflicting_footnote",
            "A material footnote prevents a compatible comparison.",
        )
    if reader.nested:
        return gap(
            "unsupported_table",
            "Nested tables are not supported by this extraction version.",
        )
    digest = "sha256:" + sha256(raw).hexdigest()
    try:
        for table_index, table in enumerate(reader.tables, 1):
            if "consolidated" not in table["caption"].lower():
                continue
            local_units = re.findall(
                r"\b([A-Z]{3})\s+in\s+(millions|thousands|billions)\b",
                " ".join(table["text"]),
                re.I,
            )
            units = local_units or re.findall(
                r"\b([A-Z]{3})\s+in\s+(millions|thousands|billions)\b",
                table["preceding_context"],
                re.I,
            )
            if not units or any(
                currency.upper() != "USD" or scale.casefold() != "millions"
                for currency, scale in units
            ):
                return gap(
                    "missing_unit_header",
                    "This table needs unambiguous local USD-in-millions context; unrelated document units cannot supply it.",
                )
            cells = grid(table["rows"])
            for r, row in enumerate(table["rows"]):
                if not row or row[0]["text"].casefold() != "revenue":
                    continue
                for (rr, c), cell in cells.items():
                    if rr != r or c == 0 or cell["header"]:
                        continue
                    if cell.get("footnote_marker"):
                        return gap(
                            "conflicting_footnote",
                            "A numeric footnote marker requires separately verified context.",
                        )
                    path = []
                    for hr in range(r):
                        header = cells.get((hr, c))
                        if header and header["header"] and header["text"] not in path:
                            path.append(header["text"])
                    header = " ".join(path)
                    match = re.fullmatch(r"Three months ended June 30 (\d{4})", header)
                    if not match:
                        continue
                    year = int(match[1])
                    original = cell["text"]
                    if not re.fullmatch(
                        r"\(?-?[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?\)?", original
                    ):
                        raise ValueError("Unsupported numeric cell")
                    number = original.replace(",", "")
                    if len(number) > 64:
                        raise ValueError("Unsupported numeric precision")
                    if number.startswith("("):
                        number = "-" + number[1:-1]
                    amount = Decimal(number) * Decimal("1000000")
                    identity = f"cell-{digest[7:19]}-{table_index}-{r}-{c}"
                    operand = {
                        "cell_id": identity,
                        "amount": format(amount, "f"),
                        "unit": "USD",
                        "scale": "1000000",
                        "currency": "USD",
                        "period_start": date(year, 4, 1).isoformat(),
                        "period_end": date(year, 6, 30).isoformat(),
                        "basis": "consolidated",
                        "table": table["caption"],
                        "row": "Revenue",
                        "header_path": path,
                        "footnotes": [],
                    }
                    result["cells"].append(
                        dict(
                            operand,
                            source_digest=digest,
                            exhibit_or_item="Consolidated results",
                            original_text=original,
                            normalized_decimal=format(amount, "f"),
                            extraction_version="grid-q2-v1",
                        )
                    )
        if len(result["cells"]) != 2:
            return gap(
                "unsupported_table",
                "Exactly two compatible consolidated Q2 cells are required.",
            )
        ordered = sorted(result["cells"], key=lambda c: c["period_end"], reverse=True)
        operands = [
            {
                k: v
                for k, v in c.items()
                if k
                not in [
                    "source_digest",
                    "exhibit_or_item",
                    "original_text",
                    "normalized_decimal",
                    "extraction_version",
                ]
            }
            for c in ordered
        ]
        result["calculation"] = compare(*operands)
        return result
    except (ValueError, InvalidOperation, KeyError, TypeError):
        return gap(
            "unsupported_table",
            "Table layout, numeric values or period context cannot be verified.",
        )
