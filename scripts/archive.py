"""Find older versions of the picked sheets in the Internet Archive and download the ones whose text differs.

A listed copy is older if its SHA-1 is not the SHA-1 of the sheet online now. Nothing is downloaded to learn that."""
import collections, csv, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch import digest, get, root

copies = collections.defaultdict(dict)
for line in (root / "data/cdx.txt").read_text().splitlines():
    url, stamp, sha, _ = line.split()
    found = re.search(r"msds/([^/]+?)-msds\.pdf$", url, re.I)
    if found:
        copies[found[1].lower()].setdefault(sha, (stamp, url))
out = []
for row in csv.DictReader(open(root / "study/picked.csv")):
    now = root / "data/nist" / f"{row['srm']}.pdf"
    if not now.exists():
        continue
    current = digest(now)
    for sha, (stamp, url) in sorted(copies[row["srm"]].items(), key=lambda x: x[1]):
        if sha != current:
            out.append({"srm": row["srm"], "stamp": stamp, "url": f"https://web.archive.org/web/{stamp}id_/{url}"})
with open(root / "study/older.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["srm", "stamp", "url"])
    w.writeheader()
    w.writerows(out)
print(len(out), "older copies of", len({o["srm"] for o in out}), "sheets", flush=True)
if "--list" not in sys.argv:
    for o in out:
        said = get(o["url"], root / "data/older" / f"{o['srm']}_{o['stamp']}.pdf")
        if said not in ("ok", "have"):
            print(o["srm"], o["stamp"], said, flush=True)
        time.sleep(1)
