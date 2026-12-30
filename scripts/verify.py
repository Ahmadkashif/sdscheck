"""Find every quoted rule in the eCFR text that was read on 2026-12-31 (data/law, from the eCFR's API)."""
import html, re, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sdscheck.rules import RULES

FILES = {"49 CFR 171": "p171.xml", "49 CFR 172.101": "hmt.xml", "49 CFR 172.203": "s172.203.xml", "49 CFR 173": "p173.xml", "29 CFR 1910.1200": "hazcom.xml"}
clean = lambda s: re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", s)))
texts, bad = {}, 0
for name, (section, link, quote) in RULES.items():
    file = next(f for k, f in FILES.items() if section.startswith(k))
    texts.setdefault(file, clean((root / "data/law" / file).read_text()))
    if clean(quote) not in texts[file]:
        bad += 1
        print("NOT FOUND", name, section)
print(len(RULES) - bad, "of", len(RULES), "quotes found word for word")
sys.exit(bool(bad))
