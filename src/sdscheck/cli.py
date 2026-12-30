import argparse
import json
import os
import sys
from pathlib import Path

from . import diff
from .extract import read, record
from .rules import check
from .table import DATE, Table, download

HERE = Path(__file__).parent


def cache():
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "sdscheck" / "table.json"


def load_table(path=None):
    if path:
        return Table.load(path)
    return Table.load(cache() if cache().exists() else HERE / "table_extract.json")


def main(argv=None):
    p = argparse.ArgumentParser(prog="sdscheck", description="Find safety data sheets that disagree with themselves or with the US hazardous materials table.")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="check sheets (PDF or text); exit code 1 if one has a conflict")
    c.add_argument("sheets", nargs="+")
    c.add_argument("--table", help="a table file saved by 'sdscheck table'")
    c.add_argument("--json", action="store_true")
    r = sub.add_parser("read", help="show the fields read from one sheet, as JSON")
    r.add_argument("sheet")
    d = sub.add_parser("diff", help="what changed between two revisions")
    d.add_argument("old")
    d.add_argument("new")
    o = sub.add_parser("owed", help="customers who still have to be sent the new sheet")
    o.add_argument("sheet", help="the new sheet")
    o.add_argument("--shipments", required=True, help="CSV: customer, product, shipped")
    o.add_argument("--sent", required=True, help="CSV: customer, product, revision")
    t = sub.add_parser("table", help="download the full federal table from the eCFR, once")
    t.add_argument("--date", default=DATE)
    t.add_argument("--out", type=Path)
    m = sub.add_parser("demo", help="run on made-up sheets and write demo/index.html")
    m.add_argument("--out", default="demo/index.html")
    a = p.parse_args(argv)
    try:
        return globals()[f"run_{a.command}"](a)
    except (ValueError, OSError, KeyError) as e:
        print(f"sdscheck: {e}", file=sys.stderr)
        return 2


def run_check(a):
    table, bad, out = load_table(a.table), False, []
    for path in a.sheets:
        rec = record(read(path))
        found = check(rec, table)
        bad |= any(f["level"] == "conflict" for f in found)
        out.append({"sheet": str(path), "record": rec, "findings": found})
        if a.json:
            continue
        t = rec["transport"]
        print(f"{Path(path).name}: {rec['product'] or 'no product name'}, dated {rec['date'] or 'unknown'}")
        print(f"  section 14: {t['status']}" + (f", {t['id']} {t['name']}, class {t['class']}, packing group {t['pg']}" if t["status"] == "regulated" else ""))
        for f in found or [None]:
            print(f"  {f['level'].upper():8} {f['says']}\n           {f['why']} [{f['section']}]" if f else "  nothing found")
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
    return int(bad)


def run_read(a):
    print(json.dumps(record(read(a.sheet)), indent=1, ensure_ascii=False))
    return 0


def run_diff(a):
    found = diff.changes(record(read(a.old)), record(read(a.new)))
    for c in found:
        print(f"{c['kind']:9} {c['field']}: {c['old'] or 'nothing'} -> {c['new'] or 'nothing'}")
    n = len(diff.matters(found))
    print(f"{n} hazard or transport change{'' if n == 1 else 's'}" if found else "no change in the fields this tool reads")
    return 0


def run_owed(a):
    rec = record(read(a.sheet))
    if not rec["date"] or not rec["product"]:
        raise ValueError(f"{a.sheet}: the sheet's product name or date could not be read")
    got = diff.owed(rec["product"], rec["date"], diff.load_csv(a.shipments, "customer", "product", "shipped"),
                    diff.load_csv(a.sent, "customer", "product", "revision"))
    print(f"{rec['product']}, sheet dated {rec['date']}")
    for r in got["late"]:
        print(f"  LATE  {r['customer']}: shipped {r['first']} without the new sheet, {r['shipments']} shipment(s) since the update")
    for r in got["with next shipment"]:
        print(f"  NEXT  {r['customer']}: send with the next shipment (last one {r['last']})")
    return int(bool(got["late"]))


def run_table(a):
    out = a.out or cache()
    rows = download(out, a.date)
    print(f"{len(rows)} rows as of {a.date} saved to {out}")
    return 0


def run_demo(a):
    from .demo import run
    return run(a.out)
