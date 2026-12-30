"""The federal Hazardous Materials Table, 49 CFR 172.101, read from the eCFR's own XML."""
import gzip
import html
import json
import re
import urllib.request
from pathlib import Path

DATE = "2026-12-28"
LINK = "https://www.ecfr.gov/current/title-49/section-172.101"
API = "https://www.ecfr.gov/api/versioner/v1/full/{date}/title-49.xml?part=172&section=172.101"
UN = re.compile(r"\b(UN|NA|ID)\s*-?\s*(\d{4})\b")


def _text(cell):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def proper_names(cell):
    """The parts in roman type. Text in italics is not part of the shipping name, 172.101(c)."""
    parts = [_text(p).strip(" ,;.") for p in re.split(r"<(?:E T=\"03\"|I)>.*?</(?:E|I)>", cell, flags=re.S)]
    return [p for p in parts if re.search(r"[A-Za-z]{3}", p)]


def parse(xml):
    """Rows with an identification number. A blank name continues the entry above it."""
    rows, name, proper, symbol, number, hazard = [], "", [], "", "", ""
    for tr in re.findall(r"<TR>(.*?)</TR>", xml, re.S):
        raw = re.findall(r"<TD[^>]*>(.*?)</TD>", tr, re.S)
        cells = [_text(c) for c in raw]
        if len(cells) != 14:
            continue
        if cells[1]:
            symbol, name, hazard, number = cells[0], cells[1], cells[2], cells[3]
            proper = proper_names(raw[1])
        else:
            hazard, number = cells[2] or hazard, cells[3] or number
        if not UN.fullmatch(number):
            continue
        rows.append({"id": number, "name": name, "proper": proper, "symbol": symbol, "class": hazard,
                     "pg": cells[4], "labels": cells[5], "special": cells[6]})
    return rows


def download(path, date=DATE):
    request = urllib.request.Request(API.format(date=date), headers={
        "User-Agent": "sdscheck/0.1", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(request, timeout=90) as r:
        body = r.read()
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    rows = parse(body.decode())
    if len(rows) < 2000:
        raise ValueError(f"only {len(rows)} rows found in the table; nothing was saved")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"source": LINK, "as_of": date, "complete": True, "rows": rows}))
    return rows


class Table:
    def __init__(self, data):
        self.as_of, self.complete, self.rows = data["as_of"], data["complete"], data["rows"]
        self.absent = set(data.get("absent", []))  # numbers looked up in the full table and not there
        self.by_id = {}
        for row in self.rows:
            self.by_id.setdefault(row["id"], []).append(row)

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text()))
