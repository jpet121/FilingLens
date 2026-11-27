from pathlib import Path
from test_ingestion import cli
from conftest import sign_in
from test_claims import ask
import json
import pytest


def test_raw_filing_cells_produce_exact_q2_change_and_locators(desk):
    result = cli("parse", "--file", str(Path("fixtures/revenue.html")))
    assert result["gap"] is None
    assert result["calculation"]["absolute_change"] == "2000000"
    assert result["calculation"]["percent_change"] == "20.00"
    assert result["calculation"]["current"]["amount"] == "12000000"
    assert result["calculation"]["prior"]["amount"] == "10000000"
    assert result["calculation"]["current"]["period_start"] == "2026-04-01"
    assert result["calculation"]["prior"]["period_start"] == "2025-04-01"
    assert result["calculation"]["current"]["header_path"] == [
        "Three months ended June 30",
        "2026",
    ]


def test_raw_table_flows_through_ingestion_query_and_cell_inspection(desk, tmp_path):
    client, credentials = desk
    source = json.loads(Path("fixtures/F1.json").read_text())
    source.update(
        evidence_id="Q2",
        source_type="10-Q",
        logical_id="Q2",
        locator="Financial statements",
        content=Path("fixtures/revenue.html").read_text(),
        section="results",
    )
    path = tmp_path / "quarter.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    result = ask(
        client, question="What is Q2 revenue year-over-year change?", sources=["10-Q"]
    ).json()
    assert result["status"] == "answered"
    assert result["computations"][0]["absolute_change"] == "2000000"
    assert result["computations"][0]["percent_change"] == "20.00"
    assert len(result["claims"][0]["evidence_ids"]) == 2
    cell = client.get(
        "/api/v1/cells/" + result["computations"][0]["current"]["cell_id"]
    ).json()
    assert cell["cell"]["original_text"] == "12"
    assert cell["cell"]["header_path"] == ["Three months ended June 30", "2026"]


@pytest.mark.parametrize(
    "variant,expected_gap",
    [
        ("zero", None),
        ("units", "missing_unit_header"),
        ("footnote", "conflicting_footnote"),
        ("superscript", "conflicting_footnote"),
        ("reordered", None),
    ],
)
def test_parser_boundary_cells_and_context(desk, tmp_path, variant, expected_gap):
    raw = Path("fixtures/revenue.html").read_text()
    if variant == "zero":
        raw = raw.replace("<td>10</td>", "<td>0</td>")
    elif variant == "units":
        raw = raw.replace("USD in millions", "USD")
    elif variant == "footnote":
        raw = raw.replace(
            "</body>", "<p>Footnote: Revenue excludes royalties.</p></body>"
        )
    elif variant == "superscript":
        raw = raw.replace("<td>12</td>", "<td>12<sup>1</sup></td>")
    else:
        raw = (
            raw.replace("2026", "YEAR_SWAP")
            .replace("2025", "2026")
            .replace("YEAR_SWAP", "2025")
        )
        raw = raw.replace("<td>12</td><td>10</td>", "<td>10</td><td>12</td>")
        raw = raw.replace("<td>22</td><td>19</td>", "<td>19</td><td>22</td>")
    path = tmp_path / "table.html"
    path.write_text(raw)
    result = cli("parse", "--file", str(path))
    if expected_gap:
        assert result["gap"]["kind"] == expected_gap
        assert result["calculation"] is None
    elif variant == "zero":
        assert result["calculation"]["absolute_change"] == "12000000"
        assert result["calculation"]["percent_change"] is None
        assert result["calculation"]["percentage_omitted_reason"] == "ZERO_PRIOR"
    else:
        assert result["calculation"]["absolute_change"] == "2000000"
        assert result["calculation"]["percent_change"] == "20.00"
