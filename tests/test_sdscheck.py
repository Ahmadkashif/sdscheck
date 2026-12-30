import json
import re
from pathlib import Path

import pytest

from sdscheck import cli, demo
from sdscheck.diff import changes, matters, owed
from sdscheck.extract import read, record, revised
from sdscheck.rules import RULES, check, same_name
from sdscheck.table import Table

ROOT = Path(__file__).parents[1]
SHEETS = ROOT / "examples/sheets"
TABLE = Table.load(ROOT / "src/sdscheck/table_extract.json")
sheet = lambda name: read(SHEETS / f"{name}.txt")


def found(text):
    return {(f["level"], f["rule"]) for f in check(record(text), TABLE)}


# 1. reading the fields

def test_reads_every_field():
    r = record(sheet("acetone"))
    assert (r["product"], r["date"]) == ("Acetone, drum grade", "2026-01-12")
    assert r["transport"] == {"status": "regulated", "id": "UN1090", "name": "Acetone", "class": "3", "subsidiary": [], "pg": "II"}
    assert {"name": "flammable liquid", "category": "2"}.items() <= r["hazards"][0].items()
    assert r["flash"]["c"] < 0


def section(n, body):
    names = {1: "IDENTIFICATION", 2: "HAZARD(S) IDENTIFICATION", 9: "PHYSICAL AND CHEMICAL PROPERTIES", 14: "TRANSPORT INFORMATION", 15: "REGULATORY INFORMATION"}
    return f"{n}. {names[n]}\n{body}\n\n"


@pytest.mark.parametrize("entry", [
    "DOT\n UN-No. UN2014\n Proper Shipping Name Hydrogen peroxide, aqueous solutions\n Hazard Class 5.1\n Subsidiary class 8\n Packing Group II",
    "DOT (US)\nUN number: 2014 Class: 5.1 (8) Packing group: II\nProper shipping name: Hydrogen peroxide, aqueous solutions\nReportable Quantity (RQ):",
    "US DOT Information:\nShipping Name: Hydrogen peroxide, aqueous solutions\nHazard Class: 5.1 (8)\nUN/NA #: UN2014\nPacking Group: II",
    "DOT: UN2014, Hydrogen peroxide, aqueous solutions, 5.1 (8), II\nIATA: UN1090, Acetone, 3, II",
])
def test_four_ways_makers_write_one_entry(entry):
    t = record(section(1, "Product name: X") + section(14, entry))["transport"]
    assert (t["id"], t["name"].lower(), t["class"], t["subsidiary"], t["pg"]) == ("UN2014", "hydrogen peroxide, aqueous solutions", "5.1", ["8"], "II")


def test_first_column_of_a_table_with_wrapped_rows():
    text = section(14, """                     DOT                TDG                IATA
UN number          UN1791             UN1830             UN1830

UN proper          Hypochlorite       SULFURIC           Sulfuric
shipping name      solutions          ACID               acid

Transport          8                  8                  8
hazard class(es)

Packing group      III                II                 II""")
    t = record(text)["transport"]
    assert (t["id"], t["name"], t["class"], t["pg"]) == ("UN1791", "Hypochlorite solutions", "8", "III")


@pytest.mark.parametrize("line, c", [
    ("Flash point: 100.4 °F", 38), ("Flash Point -18 C / 0 F", -18), ("Flash point (°C): −17", -17), ("Flash point: < -7 °C (19.4 °F)", -7)])
def test_temperatures(line, c):
    assert record(section(9, line))["flash"]["c"] == c


def test_not_applicable_is_not_a_number():
    assert record(section(9, "Flash point: not applicable\nBoiling point: 104 °C"))["flash"] is None


@pytest.mark.parametrize("text, day", [
    ("Revision Date Nov-04-2021", "2021-11-04"), ("Issue date 01/04/2019 Revision Date: 16/03/2020", "2020-03-16"),
    ("Issuing Date No data available Revision Date 03-11-2015", "2015-03-11"), ("Date of issue: 5 May 2020", "2020-05-05")])
def test_dates(text, day):
    assert revised(text, {}) == day


# 2. against the federal table

def test_clean_sheets_have_no_findings():
    for name in ("acetone", "pool-chlorinator", "brush-thinner-rev1"):
        assert check(record(sheet(name)), TABLE) == []


def test_unknown_number_wrong_class_wrong_group_wrong_name():
    assert ("conflict", "number") in found(sheet("glass-wipe"))
    assert ("conflict", "group") in found(sheet("scale-remover"))
    assert ("conflict", "class") in found(sheet("acetone").replace("Class 3, P", "Class 8, P"))
    assert ("conflict", "name") in found(re.sub(r"UN1090", "UN1219", sheet("acetone")))


def test_a_number_outside_the_short_extract_is_an_error_not_a_conflict():
    with pytest.raises(ValueError, match="sdscheck table"):
        found(sheet("acetone").replace("UN1090", "UN1993"))


def test_italic_words_are_not_part_of_the_name():
    row = {"name": "Paint related material including paint thinning, drying", "proper": ["Paint related material"]}
    assert same_name("PAINT RELATED MATERIAL", row)
    assert not same_name("Paint remover acid", row)


# 3. against itself

def test_corrosive_but_not_regulated():
    assert ("conflict", "corrosive") in found(sheet("drain-opener"))


def test_flammable_but_shipped_as_not_regulated():
    text = re.sub(r"14\. TRANSPORT INFORMATION.*?(?=15\. )", "14. TRANSPORT INFORMATION\nDOT: Not regulated.\n\n", sheet("acetone"), flags=re.S)
    assert ("conflict", "flammable liquid") in found(text)


def test_flash_point_asks_for_a_stricter_group():
    assert found(sheet("brush-thinner-rev2")) == {("look", "flash group")}


def test_units_that_do_not_convert():
    got = check(record(section(2, "Classification\nFlammable liquid Category 3\nSkin irritation Category 2") + section(9, "Flash point: 40 °C (40 °F)") + section(14, "Not regulated.")), TABLE)
    assert "units" in {f["rule"] for f in got}


# 4. says when it cannot read

def test_missing_transport_is_unread_not_clear():
    text = sheet("acetone").split("14. TRANSPORT")[0]
    assert ("unread", "no transport") in found(text)


def test_two_sheets_in_one_file():
    assert ("unread", "several") in found(sheet("acetone") + "\n" + sheet("drain-opener"))
    # a heading repeated on the next page is still one sheet
    assert ("unread", "several") not in found(sheet("acetone").replace("9. PHYSICAL", "2. HAZARD(S) IDENTIFICATION\n9. PHYSICAL"))


# 5. sources

def test_every_finding_carries_section_quote_and_link():
    for f in SHEETS.glob("*.txt"):
        for x in check(record(read(f)), TABLE):
            assert x["section"] and x["quote"] and x["link"].startswith("https://www.ecfr.gov/")
    assert len(RULES) == 17


# 6. revisions and who is owed the new sheet

def test_revision():
    got = changes(record(sheet("brush-thinner-rev1")), record(sheet("brush-thinner-rev2")))
    assert [(c["field"], c["old"], c["new"]) for c in matters(got)] == [("flammable liquid", "category 3", "category 2")]


def test_reordered_hazards_are_no_change():
    a = section(2, "Classification\nFlammable liquid Category 2\nEye irritation Category 2A")
    b = section(2, "Classification\nEye irritation   Category 2A\nFlammable liquid   Category 2")
    assert matters(changes(record(a), record(b))) == []


def test_owed():
    ship = [{"customer": c, "product": p, "shipped": d} for c, p, d in [
        ("A", "X", "2026-05-02"), ("B", "x ", "2026-05-02"), ("C", "X", "2026-04-30"), ("D", "Other", "2026-05-02")]]
    sent = [{"customer": "B", "product": "X", "revision": "2026-05-01"}, {"customer": "A", "product": "X", "revision": "2025-01-01"}]
    got = owed("X", "2026-05-01", ship, sent)
    assert [r["customer"] for r in got["late"]] == ["A"]
    assert [r["customer"] for r in got["with next shipment"]] == ["C"]


def test_bad_date_in_a_list_is_an_error():
    with pytest.raises(ValueError, match="not a date"):
        owed("X", "2026-05-01", [{"customer": "A", "product": "X", "shipped": "5/2/26"}], [])


# 7. command line and demo

def test_exit_codes(capsys, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert cli.main(["check", str(SHEETS / "acetone.txt")]) == 0
    assert cli.main(["check", str(SHEETS / "drain-opener.txt")]) == 1
    assert cli.main(["check", str(tmp_path / "none.pdf")]) == 2
    capsys.readouterr()
    cli.main(["check", "--json", str(SHEETS / "drain-opener.txt")])
    assert json.loads(capsys.readouterr().out)[0]["findings"][0]["level"] == "conflict"


def test_demo_is_self_contained(tmp_path, monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: pytest.fail("network"))
    demo.run(tmp_path / "index.html")
    page = (tmp_path / "index.html").read_text()
    assert not re.search(r"<(?:script|link|img|iframe)[^>]+(?:src|href)=|@import|url\(", page)
    assert "made up" in page and "Not legal" in page


def test_a_short_download_is_refused(tmp_path, monkeypatch):
    class Page:
        read = lambda self: b"<DIV></DIV>"
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: None
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: Page())
    with pytest.raises(ValueError, match="nothing was saved"):
        cli.download(tmp_path / "t.json")
    assert not (tmp_path / "t.json").exists()


def test_committed_study_figures_match_the_page():
    m = json.loads((ROOT / "src/sdscheck/measured.json").read_text())
    first = json.loads((ROOT / "study/first_run.json").read_text())
    assert m["one maker"]["sdscheck"] == sum(f["sdscheck"] for f in first["fields"].values())
