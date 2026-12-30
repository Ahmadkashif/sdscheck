"""Checks of one sheet against itself and against the federal rules. Each check names its section."""
import re

from .table import LINK as TABLE

ECFR = "https://www.ecfr.gov/current/title-{}/section-{}"
RULES = {
    "number": ("49 CFR 172.101(e)", TABLE,
               "Column 4 lists the identification number assigned to each proper shipping name."),
    "class": ("49 CFR 172.101(d)", TABLE,
              "Column 3 contains a designation of the hazard class or division corresponding to each proper shipping name"),
    "name": ("49 CFR 172.101(c)", TABLE,
             "Column 2 lists the hazardous materials descriptions and proper shipping names of materials designated as hazardous materials."),
    "group": ("49 CFR 172.101(f)", TABLE,
              "Column 5 specifies one or more packing groups assigned to a material corresponding to the proper shipping name and hazard class for that material."),
    "technical name": ("49 CFR 172.203(k)", ECFR.format(49, "172.203"),
                       "the technical name of the hazardous material must be entered in parentheses in association with the basic description"),
    "flammable liquid": ("49 CFR 173.120(a)", ECFR.format(49, "173.120"),
                         "a flammable liquid (Class 3) means a liquid having a flash point of not more than 60 °C (140 °F)"),
    "flash": ("29 CFR 1910.1200, Appendix B.6.1", ECFR.format(29, "1910.1200"),
              "a liquid having a flash point of not more than 93 °C (199.4 °F)"),
    "flash group": ("49 CFR 173.121(a)(1)", ECFR.format(49, "173.121"),
                    "the packing group must be determined by applying the following criteria"),
    "corrosive": ("49 CFR 173.136(a)", ECFR.format(49, "173.136"),
                  "“corrosive material” (Class 8) means a liquid or solid that causes irreversible damage to human skin at the site of contact within a specified period of time."),
    "corrosive group": ("49 CFR 173.137", ECFR.format(49, "173.137"),
                        "Materials, other than those meeting Packing Group I criteria, that cause irreversible damage to intact skin tissue within an observation period of up to 14 days, starting after the exposure time of more than three minutes but not more than 60 minutes."),
    "poison": ("49 CFR 173.132(a)(1)", ECFR.format(49, "173.132"),
               "A liquid or solid with an LD 50 for acute oral toxicity of not more than 300 mg/kg."),
    "gas": ("49 CFR 173.115", ECFR.format(49, "173.115"),
            "a flammable gas (Division 2.1) means any material which is a gas at 20 °C (68 °F) or less and 101.3 kPa (14.7 psia) of pressure"),
    "other hazard": ("49 CFR 173.2", ECFR.format(49, "173.2"),
                     "The hazard class of a hazardous material is indicated by either the class or division number or the class name."),
    "units": ("29 CFR 1910.1200(g)(5)", ECFR.format(29, "1910.1200"),
              "shall ensure that the information provided accurately reflects the scientific evidence used in making the hazard classification"),
    "date": ("29 CFR 1910.1200(g)(2)(xvi)", ECFR.format(29, "1910.1200"),
             "Section 16, Other information, including date of preparation or last revision."),
    "no transport": ("29 CFR 1910.1200(g)(2)", ECFR.format(29, "1910.1200"),
                     "OSHA will not be enforcing information requirements in sections 12 through 15"),
    "several": ("29 CFR 1910.1200(g)(2)", ECFR.format(29, "1910.1200"),
                "includes at least the following section numbers and headings"),
}
# physical hazards whose name in section 2 has one matching transport class
DIRECT = {"flammable gas": "2.1", "flammable solid": "4.1", "pyrophoric": "4.2", "self-heating": "4.2",
          "emits flammable gas in water": "4.3", "oxidizing liquid": "5.1", "oxidizing solid": "5.1",
          "oxidizer": "5.1", "organic peroxide": "5.2"}


def finding(level, rule, says, why):
    section, link, quote = RULES[rule]
    return {"level": level, "rule": rule, "says": says, "why": why,
            "section": section, "link": link, "quote": quote}


def words(name):
    name = re.sub(r"\([^()]*\)|\([^)]*$", " ", name.lower())
    name = name.replace("aluminium", "aluminum").replace("sulph", "sulf").replace("n.o.s", "nos")
    skip = {"with", "or", "and", "the", "of", "in", "a", "not", "than", "more", "less", "but", "mixture",
            "mixtures", "waste", "rq", "by", "as", "percent"}
    found = re.findall(r"[a-z]{2,}|\d+", name)
    return {w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "ous")) else w
            for w in found} - skip


def same_name(sheet, row):
    """The sheet's name fits if it covers one proper shipping name of the entry and adds no foreign word."""
    mine, full = words(sheet), words(row["name"])
    if not mine:
        return False
    extra = mine - full - {"solution", "liquid", "solid", "stabilized", "compressed", "powder"}
    choices = [words(p) for p in row["proper"]] + [words(p.split(",")[0]) for p in row["proper"]] + [full]
    return not extra and any(c and c <= mine for c in choices)


def find(record, kind, *categories):
    return [h for h in record["hazards"] if h["name"] == kind
            and (not categories or (h["category"] and h["category"].startswith(categories)))]


def against_table(record, table):
    t, out = record["transport"], []
    rows = table.by_id.get(t["id"], [])
    if not rows:
        if not table.complete and t["id"] not in table.absent:
            raise ValueError(f"{t['id']} is not in this short extract of the federal table. "
                             "Run 'sdscheck table' once to download all of it.")
        return [finding("conflict", "number", f"section 14 says {t['id']}",
                        f"No entry in the federal table has the number {t['id']}.")]
    named = [r for r in rows if t["name"] and same_name(t["name"], r)]
    listed = "; ".join(dict.fromkeys(" or ".join(r["proper"]) or r["name"] for r in rows))
    if t["name"] and not named:
        out.append(finding("conflict", "name", f"{t['id']} is named “{t['name']}”",
                           f"The table's name for {t['id']} is: {listed[:300]}."))
    rows = named or rows
    classes = {r["class"] for r in rows}
    if t["class"]:
        allowed = classes | ({"3"} if "Comb liq" in classes else set())
        if t["class"] not in allowed:
            out.append(finding("conflict", "class", f"{t['id']} is given class {t['class']}",
                               f"The table gives {t['id']} class {', '.join(sorted(classes))}."))
        else:
            rows = [r for r in rows if r["class"] == t["class"]] or rows
    groups = {r["pg"] for r in rows if r["pg"]}
    if t["pg"] and t["pg"] not in groups:
        out.append(finding("conflict", "group", f"{t['id']} is given packing group {t['pg']}",
                           f"The table allows {', '.join(sorted(groups))} for this entry." if groups
                           else "The table gives this entry no packing group."))
    elif groups and not t["pg"]:
        out.append(finding("look", "group", "section 14 gives no packing group",
                           f"The table gives {t['id']} packing group {', '.join(sorted(groups))}."))
    if named and all("G" in r["symbol"] for r in named) and "(" not in t["name"]:
        out.append(finding("look", "technical name", f"“{t['name']}” names no ingredient",
                           "The table marks this entry G, so shipping papers must name the hazardous ingredient."))
    return out


def shipped_classes(record, table):
    """Primary and other classes that section 14 covers, with the labels the table adds."""
    t = record["transport"]
    if t["status"] != "regulated":
        return set()
    rows = table.by_id.get(t["id"], [])
    match = [r for r in rows if not t["class"] or r["class"] == t["class"]]
    have = {t["class"], *t["subsidiary"]} - {None}
    for r in match:
        have |= set(re.findall(r"\d(?:\.\d)?", r["labels"]))
        if not t["class"]:
            have.add(r["class"])
    return have


def against_itself(record, table):
    t, out = record["transport"], []
    if t["status"] == "not found" or not record["classified"]:
        return out
    have = shipped_classes(record, table)
    says = ("section 14 says the product is not regulated" if t["status"] == "not regulated"
            else f"section 14 covers only class {', '.join(sorted(have)) or 'unknown'}")
    flash = record["flash"]
    warm = flash and flash["sign"] != "<" and flash["c"] > 60
    if find(record, "flammable liquid", "1", "2", "3") and not have & {"3", "2.1", "4.2"}:
        category = find(record, "flammable liquid", "1", "2", "3")[0]["category"]
        level = "conflict" if category[0] in "12" else "look"
        why = "A liquid that flashes at 60 °C or below is class 3."
        if level == "look":
            why += " Sheets may use an exception at flash points above 35 °C, so read section 14 again."
        out.append(finding(level, "flammable liquid", f"section 2 says flammable liquid, category {category}; {says}", why))
    if flash and flash["sign"] != ">" and flash["c"] <= 93 and not find(record, "flammable liquid") \
            and not find(record, "flammable gas") and not find(record, "flammable solid") and not find(record, "flammable aerosol"):
        out.append(finding("look", "flash", f"section 9 gives a flash point of {flash['c']:g} °C; section 2 does not say flammable liquid",
                           "OSHA counts a liquid as flammable up to 93 °C." + ("" if flash["c"] > 60 or have & {"3", "2.1", "4.2"}
                                                                                  else f" At 60 °C or below it is also class 3, and {says}.")))
    burns = find(record, "skin corrosion or irritation", "1")
    if burns and "8" not in have:
        out.append(finding("conflict", "corrosive", f"section 2 says skin corrosion, category {burns[0]['category']}; {says}",
                           "Skin corrosion within 4 hours is the test for class 8 too."))
    for h in find(record, "acute toxicity", "1", "2", "3"):
        if h.get("route") in ("oral", "dermal") and not have & {"6.1", "2.3"}:
            out.append(finding("conflict", "poison", f"section 2 says acute toxicity, {h['route']}, category {h['category']}; {says}",
                               "Categories 1 to 3 end at the same dose as division 6.1: 300 mg/kg by mouth, 1000 mg/kg on skin."))
            break
    for h in record["hazards"]:
        need = DIRECT.get(h["name"])
        if need and need not in have:
            out.append(finding("look", "gas" if need == "2.1" else "other hazard",
                               f"section 2 says {h['name']}" + (f", category {h['category']}" if h["category"] else "") + f"; {says}",
                               f"The matching transport class is {need}. The two tests are close but not word for word the same."))
    if find(record, "gas under pressure") and not any(c.startswith("2") for c in have):
        out.append(finding("look", "gas", f"section 2 says gas under pressure; {says}", "Compressed gases are class 2."))
    if t["status"] != "regulated":
        return out

    main = t["class"]
    here = f"section 14 says class {main}"
    if main == "3" and not find(record, "flammable liquid"):
        out.append(finding("conflict" if warm else "look", "flammable liquid", f"{here}; section 2 does not call it a flammable liquid",
                           "Class 3 is for liquids that flash at 60 °C or below." + (f" Section 9 gives {flash['sign']}{flash['c']:g} °C." if flash else "")))
    if main == "8" and not burns and not find(record, "corrosive to metal"):
        out.append(finding("look", "corrosive", f"{here}; section 2 has neither skin corrosion category 1 nor corrosive to metal",
                           "Class 8 needs one of the two."))
    if main == "6.1" and not find(record, "acute toxicity", "1", "2", "3"):
        out.append(finding("look", "poison", f"{here}; section 2 has no acute toxicity in category 1 to 3",
                           "Division 6.1 is for materials that poison at those doses."))
    if main in ("4.1", "4.2", "4.3", "5.1", "5.2") and not any(DIRECT.get(h["name"]) == main for h in record["hazards"]):
        kinds = " or ".join(k for k, v in DIRECT.items() if v == main)
        out.append(finding("look", "other hazard", f"{here}; section 2 names no such hazard", f"Section 2 would normally say {kinds}."))
    if main and main.startswith("2.") and not (find(record, "gas under pressure") or find(record, "flammable gas")
                                               or find(record, "flammable aerosol")):
        out.append(finding("look", "gas", f"{here}; section 2 names no gas hazard", "Class 2 is for gases."))
    return out + packing_group(record, table)


def packing_group(record, table):
    """Only where the table leaves a choice of group. Otherwise column 5 decides."""
    t = record["transport"]
    rows = [r for r in table.by_id.get(t["id"], []) if r["class"] == t["class"]]
    if t["name"]:
        rows = [r for r in rows if same_name(t["name"], r)] or rows
    if len({r["pg"] for r in rows if r["pg"]}) < 2 or not t["pg"]:
        return []
    rank = {"I": 1, "II": 2, "III": 3}
    flash, boiling, out = record["flash"], record["boiling"], []
    if t["class"] == "3" and flash and flash["sign"] != ">" and flash["c"] <= 60:
        if boiling and boiling["sign"] != ">" and boiling["c"] <= 35:
            due = "I"
        elif flash["c"] < 23:
            due = "II"
        else:
            due = "III" if not flash["sign"] else None
        # no boiling point: group I cannot be ruled out, so only a too-mild group is reported
        if due and rank[t["pg"]] > rank[due]:
            level = "look" if (due, t["pg"]) == ("II", "III") else "conflict"
            out.append(finding(level, "flash group", f"section 14 says packing group {t['pg']}; section 9 gives a flash point of {flash['c']:g} °C"
                               + (f" and boiling at {boiling['c']:g} °C" if due == "I" else ""),
                               f"Those figures give packing group {due}." + (" Thick liquids may be moved to III, see 173.121(b)." if level == "look" else "")))
        elif due and rank[t["pg"]] < rank[due] and boiling:
            out.append(finding("look", "flash group", f"section 14 says packing group {t['pg']}; section 9 gives a flash point of {flash['c']:g} °C",
                               f"The flash point alone gives packing group {due}. A second hazard can call for a stricter one."))
    burns = [h["category"] for h in find(record, "skin corrosion or irritation", "1A", "1B", "1C")]
    if t["class"] == "8" and burns:
        due = {"1A": "I", "1B": "II", "1C": "III"}[min(burns)]
        if rank[t["pg"]] != rank[due]:
            out.append(finding("conflict" if rank[t["pg"]] > rank[due] else "look", "corrosive group",
                               f"section 2 says skin corrosion, category {min(burns)}; section 14 says packing group {t['pg']}",
                               f"The test times for category {min(burns)} are those of packing group {due}."))
    return out


def check(record, table):
    t = record["transport"]
    out = against_table(record, table) if t["status"] == "regulated" else []
    out += against_itself(record, table)
    if t["status"] == "not found":
        out.append(finding("unread", "no transport", "no transport statement was found",
                           "Section 14 is missing or could not be read. OSHA does not enforce sections 12 to 15."))
    if record.get("sheets", 1) > 1:
        out.append(finding("unread", "several", f"this file holds {record['sheets']} sheets and only the first was read",
                           "Split the file, then check each sheet."))
    for name, label in (("flash", "flash point"), ("boiling", "boiling point")):
        v = record[name]
        if v and v.get("f") is not None and abs(v["c"] * 9 / 5 + 32 - v["f"]) > 3:
            out.append(finding("look", "units", f"section 9 gives the {label} as {v['c']:g} °C and {v['f']:g} °F",
                               f"{v['c']:g} °C is {v['c'] * 9 / 5 + 32:.0f} °F, so one of the two is wrong."))
    if not record["date"]:
        out.append(finding("look", "date", "no date was found", "A sheet must show when it was prepared or last revised."))
    order = {"conflict": 0, "look": 1, "unread": 2}
    return sorted(out, key=lambda f: order[f["level"]])
