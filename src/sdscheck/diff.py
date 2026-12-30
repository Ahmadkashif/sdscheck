"""What changed between two revisions of a sheet, and who still has to be sent the new one."""
import csv
from datetime import date

FIELDS = [("status", "transport status"), ("id", "UN number"), ("name", "shipping name"),
          ("class", "transport class"), ("subsidiary", "other transport classes"), ("pg", "packing group")]


def _hazards(record):
    out = {}
    for h in record["hazards"]:
        out.setdefault(h["name"] + (f", {h['route']}" if h.get("route") else ""), []).append(h["category"] or "no category")
    return {k: " and ".join(v) for k, v in out.items()}


def _degrees(t):
    return f"{t['sign']}{t['c']:g} °C" if t else None


def changes(old, new):
    out = []

    def add(kind, field, a, b):
        if a != b:
            out.append({"kind": kind, "field": field, "old": a, "new": b})

    before, after = _hazards(old), _hazards(new)
    for name in list(dict.fromkeys([*before, *after])):
        a, b = before.get(name), after.get(name)
        add("hazard", name, f"category {a}" if a else None, f"category {b}" if b else None)
    for key, label in FIELDS:
        a, b = old["transport"][key], new["transport"][key]
        if key == "subsidiary":
            a, b = ", ".join(a) or None, ", ".join(b) or None
        if key == "name" and a and b and a.lower() == b.lower():
            continue
        add("transport", label, a, b)
    add("property", "flash point", _degrees(old["flash"]), _degrees(new["flash"]))
    add("property", "boiling point", _degrees(old["boiling"]), _degrees(new["boiling"]))
    add("date", "date", old["date"], new["date"])
    return out


def matters(found):
    return [c for c in found if c["kind"] in ("hazard", "transport")]


def _day(text, where):
    try:
        return date.fromisoformat(text.strip())
    except (ValueError, AttributeError):
        raise ValueError(f"{where}: '{text}' is not a date like 2026-05-31") from None


def owed(product, revised, shipments, sent):
    """29 CFR 1910.1200(g)(7)(i): the new sheet goes with the first shipment after the update."""
    new = _day(revised, "revision date")
    key = product.strip().lower()
    has = {r["customer"].strip() for r in sent
           if r["product"].strip().lower() == key and _day(r["revision"], "sent list") >= new}
    seen = {}
    for r in shipments:
        if r["product"].strip().lower() == key:
            seen.setdefault(r["customer"].strip(), []).append(_day(r["shipped"], "shipments"))
    late, next_time = [], []
    for customer, days in sorted(seen.items()):
        if customer in has:
            continue
        since = sorted(d for d in days if d > new)
        if since:
            late.append({"customer": customer, "first": since[0].isoformat(), "shipments": len(since)})
        else:
            next_time.append({"customer": customer, "last": max(days).isoformat()})
    return {"late": late, "with next shipment": next_time}


def load_csv(path, *columns):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    missing = set(columns) - set(rows[0] if rows else columns)
    if missing:
        raise ValueError(f"{path}: missing column {', '.join(sorted(missing))}")
    return rows
