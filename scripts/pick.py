"""Choose the study sheets before reading any of them: every sheet the archive holds in more than one version, plus a seeded random 200."""
import collections, csv, random, re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
versions, urls = collections.defaultdict(dict), {}
for line in (root / "data/cdx.txt").read_text().splitlines():
    url, stamp, digest, _ = line.split()
    found = re.search(r"msds/([^/]+?)-msds\.pdf$", url, re.I)
    if not found or "%" in found[1] or "(" in found[1]:
        continue
    key = found[1].lower()
    urls[key] = url.replace("http://", "https://").replace(":80", "")
    versions[key].setdefault(digest, stamp)
several = sorted(k for k in versions if len(versions[k]) > 1)
rest = sorted(set(versions) - set(several))
sample = sorted(random.Random(28).sample(rest, 200))
with open(root / "study/picked.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["srm", "picked_as", "url"])
    for k in several:
        out.writerow([k, "several versions", urls[k]])
    for k in sample:
        out.writerow([k, "random", urls[k]])
print(len(versions), "listed,", len(several), "with several versions,", len(sample), "random")
