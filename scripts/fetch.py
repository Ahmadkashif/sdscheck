"""Download the study's sheets, one request at a time, into data/ (git-ignored). Skips files already there."""
import base64, csv, hashlib, sys, time, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
agent = {"User-Agent": "sdscheck-research/0.1"}


def get(url, path):
    if path.exists():
        return "have"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=agent), timeout=30) as r:
            body = r.read()
    except OSError as e:
        return f"failed: {e}"
    finally:
        time.sleep(0.4)
    if not body.startswith(b"%PDF"):
        return "not a PDF"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return "ok"


def digest(path):
    return base64.b32encode(hashlib.sha1(path.read_bytes()).digest()).decode()


if __name__ == "__main__":
    rows = list(csv.DictReader(open(root / "study/picked.csv")))
    part, parts = (int(x) for x in (sys.argv[1:3] or ["0", "1"]))
    for row in rows[part::parts]:
        said = get(row["url"], root / "data/nist" / f"{row['srm']}.pdf")
        if said not in ("ok", "have"):
            print(row["srm"], said, flush=True)
    print("done", len(list((root / "data/nist").glob("*.pdf"))))
