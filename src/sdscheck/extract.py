"""Turn the text of a safety data sheet into a short record. No model is used."""
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

HEADINGS = {
    1: r"(substance|identification|product|chemical|company)", 2: r"(hazard|composition|identification of (?:the )?hazard)",
    3: r"(composition|hazard)", 4: r"first", 5: r"fire", 6: r"accidental", 7: r"handling",
    8: r"exposure", 9: r"physical", 10: r"stability", 11: r"toxicolog", 12: r"ecolog",
    13: r"disposal", 14: r"transport", 15: r"regulat", 16: r"other",
}
HEADING = re.compile(r"^[ \t.]*(?:\w?[ \t]*(?:\*[ \t]*)+)?(?:section[ \t]*)?(1[0-6]|[1-9])[ \t]*[.:)\-\u2013\u2014]*[ \t]*([A-Za-z].*)$", re.I)
NOT_GIVEN = re.compile(r"not (?:available|applicable|determined|established)|no data|unknown|\bn/?a\b", re.I)

# hazard name, how sheets write it. Longer names come before shorter ones that they contain.
HAZARDS = [
    ("flammable liquid", r"flammable liquids?|combustible liquids?|flam\.? ?liq\.?"),
    ("flammable gas", r"(?<!non-)(?<!non)(?<!non )flammable gas(?:es)?|flam\.? ?gas"),
    ("flammable solid", r"flammable solids?|flam\.? ?sol\.?"),
    ("flammable aerosol", r"(?:flammable )?aerosols?"),
    ("oxidizing liquid", r"oxidi[sz]ing liquids?|ox\.? ?liq\.?"),
    ("oxidizing solid", r"oxidi[sz]ing solids?|ox\.? ?sol\.?"),
    ("oxidizer", r"oxidi[sz]ers?|oxidi[sz]ing (?!liquid|solid|gas)\w*"),
    ("oxidizing gas", r"oxidi[sz]ing gas(?:es)?"),
    ("gas under pressure", r"gas(?:es)? under pressure|compressed gas|liquefied gas|dissolved gas|press\.? ?gas"),
    ("corrosive to metal", r"corrosive to metals?|met\.? ?corr\.?"),
    ("pyrophoric", r"pyrophoric (?:liquid|solid)s?"),
    ("self-heating", r"self-heating"),
    ("emits flammable gas in water", r"(?:in contact with water|water[- ]reactive|emits? flammable gas)"),
    ("organic peroxide", r"organic peroxides?"),
    ("explosive", r"explosives?"),
    ("skin corrosion or irritation", r"skin (?:corrosion|irritation|corrosive|corr\.?|irrit\.?)(?:\s*/\s*(?:skin )?(?:irritation|corrosion))?"),
    ("eye damage or irritation", r"(?:serious )?eye (?:damage|irritation|dam\.?|irrit\.?)(?:\s*/\s*(?:serious )?(?:eye )?(?:irritation|damage))?"),
    ("respiratory sensitizer", r"respiratory sensiti[sz]\w*|resp\. sens\.?"),
    ("skin sensitizer", r"skin sensiti[sz]\w*|skin sens\.?|sensiti[sz]ation[, ]+skin"),
    ("germ cell mutagen", r"(?:germ cell )?mutagen\w*|muta\."),
    ("carcinogen", r"carcinogen\w*|carc\."),
    ("reproductive toxicity", r"reproductive tox\w*|repr\.|toxic to reproduction"),
    ("organ toxicity, repeated", r"(?:stot|specific target organ tox\w*)[^\n]{0,40}?repeat(?:ed)?(?: exposure)?|stot re\b"),
    ("organ toxicity, single", r"(?:stot|specific target organ tox\w*)(?:[^\n]{0,40}?single(?: exposure)?| se\b)?"),
    ("aspiration hazard", r"aspiration(?: hazard| tox\w*)?|asp\. tox\."),
    ("acute toxicity", r"acute (?:(?:oral|dermal|inhalation) )?tox\w*"),
]
NAMES = re.compile("|".join(f"(?P<h{i}>{p})" for i, (_, p) in enumerate(HAZARDS)), re.I)
CATEGORY = re.compile(r"(?:\b(?:cat(?:egory|\.)?|sub-?category)\s*\.?:?\s*|\A[\s.]*)([1-5][A-C]?)\b", re.I)
ROUTE = re.compile(r"\b(oral|dermal|inhalation)\b", re.I)
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
         r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
DATE = re.compile(rf"\b(?:(?P<d>\d{{1,2}})[ -](?P<m>{MONTH})[ ,-]+(?P<y>\d{{4}})"
                  rf"|(?P<m2>{MONTH})\.?[ -](?P<d2>\d{{1,2}}),?[ -](?P<y2>\d{{4}})"
                  r"|(?P<iso>\d{4}-\d{2}-\d{2})|(?P<us>\d{1,2}[/.-]\d{1,2}[/.-]\d{4}))\b", re.I)
CLASS = r"([1-9](?:\.[1-6])?[A-S]?)"


def read(path):
    """Text of a .txt or .pdf file. PDFs need poppler's pdftotext."""
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        return tidy(path.read_text(errors="replace"))
    if not shutil.which("pdftotext"):
        raise ValueError("reading a PDF needs pdftotext, from the poppler-utils package")
    done = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=60)
    if done.returncode or len(done.stdout.strip()) < 100:
        raise ValueError(f"{path.name}: no text found, so it may be a scan")
    return tidy(done.stdout)


def tidy(text):
    """Plain hyphens for the look-alikes some makers use, and no *** marks for changed lines."""
    return re.sub(r"\*{3}", "   ", re.sub("[\u2010\u2011]", "-", text))


def sections(text):
    """Split on the numbered headings. A heading must come after the one before it."""
    found, last, lines = {}, 0, []
    for line in text.replace("\f", "\n").splitlines():
        m = HEADING.match(line)
        if m and int(m[1]) > last and re.match(HEADINGS[int(m[1])], m[2], re.I) and len(m[2]) < 90:
            last = int(m[1])
            lines = found.setdefault(last, [])
            after = re.split(r"\binformation\b|:", m[2], maxsplit=1, flags=re.I)
            if len(after) > 1 and len(after[1].strip()) > 12:
                lines.append(after[1])
        else:
            lines.append(line)
    return {n: "\n".join(ls) for n, ls in found.items()}


def sheets_inside(text):
    """How many sheets one file holds: a section 2 heading that comes after a section 14 heading starts another."""
    count, ended = 1, False
    for m in filter(None, map(HEADING.match, text.replace("\f", "\n").splitlines())):
        if m[1] in ("2", "14") and re.match(HEADINGS[int(m[1])], m[2], re.I) and len(m[2]) < 60:
            count += ended and m[1] == "2"
            ended = m[1] == "14"
    return count


def first_column(section):
    """Keep the first column of a table that sets DOT beside other rules, such as DOT, TDG and IATA."""
    lines = section.split("\n")
    for i, line in enumerate(lines):
        ids = list(re.finditer(r"\b(?:UN|NA) ?\d{4}\b", line))
        if len(ids) > 1 and re.search(r"^\s*(?:US )?DOT\b.*\b(?:TDG|IMDG|IATA|ICAO|ADR)\b", "\n".join(lines[max(0, i - 6):i]), re.M):
            rows = re.split(r"\n\s*\n|\n(?=\s*(?:packing|environmental|additional)\b)", "\n".join(x[:ids[1].start()] for x in lines[i:]), flags=re.I)
            # a wrapped row has half its label and half its value on each line
            cells = [[re.split(r"\s{2,}", x.strip(), maxsplit=1) + [""] for x in row.split("\n")] for row in rows]
            return "DOT " + "\n".join(" ".join(c[k] for c in row).strip() for row in cells for k in (0, 1))
    return section


def to_date(text):
    m = DATE.search(text or "")
    if not m:
        return None
    try:
        if m["iso"]:
            return m["iso"]
        if m["us"]:
            a, b, year = (int(x) for x in re.split(r"[/.-]", m["us"]))
            month, day = (b, a) if a > 12 else (a, b)  # US order, unless that cannot be a date
            return datetime(year, month, day).date().isoformat()
        day, month, year = (m["d"], m["m"], m["y"]) if m["d"] else (m["d2"], m["m2"], m["y2"])
        return datetime.strptime(f"{day} {month[:3]} {year}", "%d %b %Y").date().isoformat()
    except ValueError:
        return None


def revised(text, parts):
    for area in (text[:4000], parts.get(16, ""), text):
        for label in (r"revision date|date of revision|last revis\w+|revised(?: on)?", r"date of issue|issue date|issued|date prepared|\bdate\b"):
            for m in re.finditer(label, area, re.I):
                found = to_date(area[m.end():m.end() + 160])
                if found:
                    return found
    return None


def hazards(section):
    """Hazard names with their category. A name without a category is kept, with category None."""
    head = re.split(r"^\s*(?:label elements|symbols?\b|signal word|pictogram|hazard statement)", section, maxsplit=1, flags=re.I | re.M)[0]
    if len(head.strip()) < 20:
        head = section
    head = re.sub(r"^\s*note:.*?(?=^\s*(?:classification|physical hazard|health hazard)|\Z)", "", head, flags=re.I | re.S | re.M)
    out, names = [], list(NAMES.finditer(head))
    for i, m in enumerate(names):
        end = names[i + 1].start() if i + 1 < len(names) else len(head)
        tail = head[m.end():min(end, m.end() + 220)]
        line = head[head.rfind("\n", 0, m.start()) + 1:m.end()]
        if re.search(r"\b(?:not|no|non)\b[^\n]{0,30}$", line[:len(line) - len(m[0])], re.I) or re.match(r"[\s:.\-]*not (?:classified|applicable)", tail, re.I):
            continue
        name = HAZARDS[int(m.lastgroup[1:])][0]
        category = CATEGORY.search(tail)
        route = ROUTE.search(m[0] + tail) if name == "acute toxicity" else None
        if not category and name in ("explosive", "aspiration hazard", "carcinogen", "oxidizer", "germ cell mutagen"):
            continue
        entry = {"name": name, "category": category[1].upper() if category else None}
        if name == "acute toxicity":
            entry["route"] = route[1].lower() if route else None
        if entry not in out:
            out.append(entry)
    return out


def transport(section):
    """The US road entry of section 14: the first UN number, or the statement that nothing applies."""
    flat = re.sub(r"\s+", " ", first_column(section))
    blank = {"status": "not found", "id": None, "name": None, "class": None, "subsidiary": [], "pg": None}
    from .table import UN
    flat = re.sub(r"\b(?:UN|NA|ID)(?:/(?:NA|ID))?[ -]*(?:number|no\b\.?|#)[^\d]{0,30}?(\d{4})\b", r" UN\1 ", flat, flags=re.I)
    dot = re.search(r"\b(?:U\.?S\.? )?DOT\b|49 CFR", flat)
    m = UN.search(flat, dot.start()) if dot else None
    m = m or UN.search(flat)
    not_regulated = re.search(r"not (?:a )?(?:regulated|subject|classified|dangerous|hazardous|restricted)|non-?regulated", flat, re.I)
    if not m or (not_regulated and not_regulated.start() < m.start()):
        if not_regulated:
            return {**blank, "status": "not regulated"}
        if not m:
            return blank
    following = UN.search(flat, m.end())
    while following and following[0] == m[0]:
        following = UN.search(flat, following.end())
    entry = flat[m.start():min(m.end() + 500, following.start() if following else len(flat))]
    rest = entry[len(m[0]):]
    # some layouts put the name and class above the number
    above = [x for x in re.finditer(r"(?:proper )?shipping name\s*:?", flat[max(0, m.start() - 160):m.start()], re.I)]
    if above and not re.search(r"packing group", flat[max(0, m.start() - 160) + above[-1].start():m.start()], re.I):
        rest = flat[max(0, m.start() - 160) + above[-1].start():m.start()] + " " + re.split(r"(?:proper )?shipping name", rest, flags=re.I)[0]
    if re.search(r"(?:not (?:a )?(?:regulated|subject|restricted)|excepted from)", rest[:160], re.I):
        return {**blank, "status": "not regulated", "id": m[1].upper() + m[2]}
    pg = re.search(r"(?:packing|packaging) group\s*(?:\(PG\))?[:,]?\s*(III|II|I)\b|\bPG\s*:?\s*(III|II|I)\b", rest, re.I)
    named = re.search(rf"(?:hazard |transport )?(?:class|division)(?:\(e?s\))?(?:/division)?\s*(?:\(e?s\))?[: ]*{CLASS}(?!\d|\.\d)", rest, re.I)
    short = re.search(rf"[,;]\s*{CLASS}\s*(?=[,;(]|$)", rest)
    cls = min((c for c in (named, short) if c), key=lambda c: c.start(), default=None)
    if cls and not pg:
        pg = re.match(r"()\s*(?:\([\d., ]+\))?\s*[,;]\s*(III|II|I)\b", rest[cls.end():])
    extra = []
    if cls:
        after = rest[cls.end():cls.end() + 60]
        got = re.match(r"\s*[,;]?\s*(?:\(|sub(?:sidiary|-?\s?risk)[^\d]{0,25})?\s*([1-9](?:\.[1-6])?(?:(?:,| and)\s*[1-9](?:\.[1-6])?)*)(?=\s*(?:[),;.]|$|packing|labels?\b|\bPG))", after, re.I)
        got = got or re.search(r"subsidiary (?:risk|hazard|class)[^.]*?class ([1-9](?:\.[1-6])?)", rest[cls.end():], re.I)
        extra = re.findall(r"[1-9](?:\.[1-6])?", got[1]) if got else []
    label = re.search(r"(?:proper )?shipping name\s*:?\s*([^;:]+?)(?=\s*(?:hazard|transport|class|packing|subsid|reportable|poison|\d+\.\d|[,;]\s*[1-9]|$))", rest, re.I)
    if label:
        name = label[1]
    else:
        ends = [x.start() for x in (cls, pg) if x and x.string is rest]
        name = rest[:min(ends)] if ends else rest[:120]
    name = re.sub(r"\s+", " ", name).strip(" ,;:.-")
    return {"status": "regulated", "id": m[1].upper() + m[2], "name": name or None,
            "class": cls[1] if cls else None, "subsidiary": extra, "pg": (pg[1] or pg[2]).upper() if pg else None}


def celsius(section, label):
    """First temperature after a label. Returns (value, sign), sign being '<', '>' or ''."""
    m = re.search(label + r"[^\n]*", section, re.I)
    if not m:
        return None
    value = m[0][re.match(label, m[0], re.I).end():]
    in_label = re.search(r"^[^\d:]*\(\s*[°º˚]\s*([CF])\s*\)\s*:?", value)
    lead = re.match(r"\s*(?:[<>≤≥]\s*)?[-\u2212\u2013]?\s?\d+(?:\.\d+)?(?=\s*(?:$|\(|\u2013|-|to\b)|\s\s)", value[in_label.end():]) if in_label else None
    if lead:
        value = lead[0] + f" °{in_label[1]}" + value[in_label.end() + lead.end():]
    else:
        value = re.sub(r"^([^\d]*?-?\d+(?:\.\d+)?)\s*(?:to|\u2013|-)\s*-?\d+(?:\.\d+)?\s*((?:°|º|˚|deg\.?)\s*[CF])", r"\1 \2", value)
    if not re.search(r"\d", value) and not NOT_GIVEN.search(value):
        following = section[m.end():].lstrip("\n").split("\n", 1)[0]
        value = following if re.search(r"\d\s*°", following) else value
    t = re.search(r"([<>≤≥]?)\s*([\-\u2212\u2013]?\s?\d+(?:\.\d+)?)\s*(?:°|º|˚|deg\.?)?\s*([CF])\b", value)
    if not t:
        return None
    # prefer a Celsius figure when both are given
    both = re.search(r"([<>≤≥]?)\s*([\-\u2212\u2013]?\s?\d+(?:\.\d+)?)\s*(?:°|º|˚|deg)?\s*C\b", value)
    sign, number, unit = (both[1], both[2], "C") if both else (t[1], t[2], t[3])
    number = float(re.sub(r"[\u2212\u2013]", "-", number).replace(" ", ""))
    if unit == "F":
        number = round((number - 32) * 5 / 9, 1)
    other = re.search(r"([\-\u2212\u2013]?\s?\d+(?:\.\d+)?)\s*(?:°|º|˚|deg)?\s*F\b", value) if both else None
    ranged = re.search(r"\d\s*(?:°|º|˚)?\s*C?\s*(?:to|\u2013|-)\s*\d", value)
    return {"c": number, "sign": {"≤": "<", "≥": ">"}.get(sign, sign),
            "f": float(re.sub(r"[\u2212\u2013]", "-", other[1]).replace(" ", "")) if other and not ranged else None}


def product(text):
    for label in (r"SRM Name:|RM Name:", r"trade name\s*:?", r"product name\s*:?", r"product identifier\s*:?"):
        m = re.search(rf"(?:{label})[ \t]*(\S[^\n]*)", text, re.I)
        if m:
            return re.sub(r"\s{2,}.*", "", m[1]).strip(" :")
    return None


def record(text):
    parts = sections(text)
    if 14 not in parts:
        # short notices in place of a full sheet carry a "Transport Information:" paragraph
        m = re.search(r"^\s*transport\w* information:?(.*?)(?=\n\s*\n|\Z)", text, re.I | re.S | re.M)
        if m:
            parts[14] = m[1]
    physical = parts.get(9, "")
    return {
        "product": product(text),
        "date": revised(text, parts),
        "sheets": sheets_inside(text),
        "sections": sorted(parts),
        "hazards": hazards(parts.get(2, "")),
        "classified": bool(parts.get(2)),
        "transport": transport(parts.get(14, "")),
        "flash": celsius(physical, r"flash\s*point"),
        "boiling": celsius(physical, r"(?:initial )?boiling point(?: and boiling range|/boiling range|/range|, initial[^\n:]*)?"),
    }
