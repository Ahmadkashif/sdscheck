"""Build the demo page from the made-up sheets in examples/. Works offline."""
import html
import json
from pathlib import Path

from .diff import changes, load_csv, owed
from .extract import read, record
from .rules import check
from .table import DATE, Table

HERE = Path(__file__).parent
EXAMPLES = HERE.parents[1] / "examples"
ORDER = ["scale-remover", "drain-opener", "glass-wipe", "brush-thinner-rev2", "acetone", "pool-chlorinator"]
MARK = {"conflict": "Conflict", "look": "Look", "unread": "Unread"}
e = lambda s: html.escape(str(s))


def diamond(cls):
    """A plain diamond with the class number, drawn here. Not an official placard."""
    fill, ink = {"3": ("#c8202b", "#fff"), "8": ("#fff", "#15191c"), "5": ("#f2c500", "#15191c"), "6": ("#fff", "#15191c")}.get((cls or "")[:1], ("#dfe4e6", "#15191c"))
    half = '<path d="M8 32h48L32 56Z" fill="#15191c"/>' if cls == "8" else ""
    number = f'<text x="32" y="{30 if cls == "8" else 39}" text-anchor="middle" font-size="{16 if cls == "8" else 20 if cls else 13}" font-weight="700" fill="{ink}">{e(cls or "none")}</text>'
    return f'<svg class="dia" viewBox="0 0 64 64" role="img" aria-label="{"class " + e(cls) if cls else "no class"}"><path d="M32 4 60 32 32 60 4 32Z" fill="{fill}" stroke="#15191c" stroke-width="2"/>{half}{number}</svg>'


def panel(name, table):
    r = record(read(EXAMPLES / "sheets" / f"{name}.txt"))
    found = check(r, table)
    t, rules = r["transport"], {f["rule"] for f in found}
    haz = "".join(f"<li>{e(h['name'].capitalize())}{', ' + e(h['route']) if h.get('route') else ''} <b>{e(h['category'])}</b></li>" for h in r["hazards"])
    flash = f"<p class=small>Flash point {r['flash']['sign']}{r['flash']['c']:g} °C</p>" if r["flash"] else ""
    if t["status"] == "regulated":
        ship = f"{diamond(t['class'])}<div><b>{t['id']}</b><br>{e(t['name'])}<br>Class {t['class']}, packing group {t['pg']}</div>"
    else:
        ship = f"{diamond(None)}<div><b>Not regulated</b></div>"
    rows = table.by_id.get(t["id"], []) if t["id"] else []
    if rows:
        near = [x for x in rows if any(p.lower() == t["name"].lower() for p in x["proper"])] or rows
        groups = ", ".join(dict.fromkeys(x["pg"] for x in near))
        fed = f"{diamond(near[0]['class'])}<div><b>{t['id']}</b><br>{e(' or '.join(near[0]['proper']))}<br>Class {near[0]['class']}, packing group {groups}</div>"
    else:
        fed = f"{diamond(None)}<div><b>{'No such number' if t['id'] else 'No number to look up'}</b></div>"
    inside = rules & {"corrosive", "corrosive group", "flash group", "flammable liquid", "other hazard", "poison", "flash"}
    outside = rules & {"number", "name", "class", "group"}
    hard = {f["rule"] for f in found if f["level"] == "conflict"}
    link = lambda bad, quiet=False: '<div class="join none" aria-hidden="true"></div>' if quiet else f'<div class="join {"bad" if bad else "ok"}"><span>{"≠" if bad else "="}</span><small>{"agree" if not bad else "disagree" if bad & hard else "look"}</small></div>'
    notes = "".join(f"""<li class="{f['level']}"><span class=tag>{MARK[f['level']]}</span><div><b>{e(f['says'][0].upper() + f['says'][1:])}</b><p>{e(f['why'])}</p>
<p class=law><a href="{e(f['link'])}">{e(f['section'])}</a> “{e(f['quote'].replace('“', '‘').replace('”', '’'))}”</p></div></li>""" for f in found) or '<li class=fine><span class=tag>Clear</span><div><b>Nothing found</b><p>The two sections and the federal table agree.</p></div></li>'
    worst = found[0]["level"] if found else "fine"
    tab = f'<button type=button role=tab id="t-{name}" aria-controls="p-{name}" class="{worst}"><i></i><span>{e(r["product"])}<small>{MARK.get(worst, "Clear")}</small></span></button>'
    return tab, f"""<section class=sheet role=tabpanel id="p-{name}" aria-labelledby="t-{name}">
<h3>{e(r['product'])} <small>sheet dated {r['date']}</small></h3>
<div class=three><div class=cell><h4>Section 2: hazards</h4><ul>{haz}</ul>{flash}</div>{link(inside)}
<div class=cell><h4>Section 14: transport</h4><div class=ship>{ship}</div></div>{link(outside, not t['id'])}
<div class=cell><h4>Federal table</h4><div class=ship>{fed}</div></div></div>
<ul class=notes>{notes}</ul></section>"""


def revision():
    old, new = (record(read(EXAMPLES / "sheets" / f"brush-thinner-rev{n}.txt")) for n in (1, 2))
    rows = "".join(f"<tr><th scope=row>{e(c['field'].capitalize())}</th><td>{e(c['old'] or 'none')}</td><td>{e(c['new'] or 'none')}</td></tr>" for c in changes(old, new) if c["kind"] != "date")
    got = owed(new["product"], new["date"], load_csv(EXAMPLES / "shipments.csv", "customer", "product", "shipped"), load_csv(EXAMPLES / "sent.csv", "customer", "product", "revision"))
    late = "".join(f"<li class=conflict><span class=tag>Late</span><div><b>{e(r['customer'])}</b><p>Shipped {r['first']} without the new sheet.</p></div></li>" for r in got["late"])
    soon = "".join(f"<li class=look><span class=tag>Next</span><div><b>{e(r['customer'])}</b><p>Send it with the next shipment. Last one was {r['last']}.</p></div></li>" for r in got["with next shipment"])
    return f"""<div class=two><div><h3>What changed</h3><table><thead><tr><td></td><th scope=col>{old['date']}</th><th scope=col>{new['date']}</th></tr></thead><tbody>{rows}</tbody></table>
<p class=small>The packing group stayed at III, which is why the new sheet is flagged above.</p></div>
<div><h3>Who still needs the new sheet</h3><ul class=notes>{late}{soon}</ul>
<p class=small>The new sheet goes with the first shipment after an update, <a href="https://www.ecfr.gov/current/title-29/section-1910.1200">29 CFR 1910.1200(g)(7)(i)</a>.</p></div></div>"""


def study():
    m = json.loads((HERE / "measured.json").read_text())
    bar = lambda n, of, who: f'<div class="bar {who}"><i style="width:{100 * n / of:.1f}%"></i><span>{n} of {of}</span></div>'
    errors = "".join(f"<tr><th scope=row>{e(k[0].upper() + k[1:])}</th><td>{bar(v['sdscheck'], v['tried'], 'us')}</td><td>{bar(v['table lookup'], v['tried'], 'them')}</td></tr>" for k, v in m["planted"]["errors"].items())
    names = {"one maker": "one maker, one layout"}
    reading = "".join(f"<tr><th scope=row>{m[k]['sheets']} sheets, {label}</th><td>{bar(m[k]['sdscheck'], m[k]['fields'], 'us')}</td><td>{bar(m[k]['baseline'], m[k]['fields'], 'them')}</td></tr>" for k, label in names.items())
    r, p = m["revisions"], m["planted"]
    return f"""<h3>Planted errors caught</h3><p>We put one error at a time into {p['sheets']} real government sheets. Left alone, {p['flagged unchanged']} was flagged. About half of these sheets were also used while writing the checks.</p>
<table class=bars><thead><tr><td></td><th scope=col>sdscheck</th><th scope=col>Table lookup only</th></tr></thead><tbody>{errors}</tbody></table>
<h3>Fields read correctly, first try</h3><p>On one maker's uniform sheets, one search pattern per field does nearly as well. We have too few sheets from other makers for a fair figure, and a new layout can be misread.</p>
<table class=bars><thead><tr><td></td><th scope=col>sdscheck</th><th scope=col>One pattern per field</th></tr></thead><tbody>{reading}</tbody></table>
<h3>Real revisions</h3><p>In {r['pairs']} real old and new pairs, {r['text changed']} had changed text. In {r['matters'] or 'none'} did a hazard class or the transport entry change.</p>"""


CSS = """
:root{--ink:#15191c;--soft:#566068;--line:#c9d0d3;--bg:#e9edee;--card:#fff;--red:#b3141f;--amber:#8a5a00;--green:#146b4a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,"Segoe UI",Roboto,Arial,sans-serif}
main,header>div{max-width:1080px;margin:auto;padding:0 20px}header{background:#f2c500;border-bottom:10px solid var(--ink)}header>div{padding-top:30px;padding-bottom:26px}
h1,h2,h3{font-family:"Arial Narrow","Roboto Condensed","Liberation Sans Narrow",Arial,sans-serif;line-height:1.1;text-wrap:balance}
h1{font-size:clamp(30px,6vw,52px);margin:6px 0 12px;max-width:19ch}header p{margin:0;max-width:62ch}header .name{font-weight:700}
h2{font-size:30px;margin:44px 0 14px}h3{font-size:21px;margin:0 0 12px}h3 small{font:14px system-ui,sans-serif;color:var(--soft)}h4{margin:0 0 10px;font-size:14px;color:var(--soft)}
p{margin:0 0 12px}.small{font-size:14px;color:var(--soft)}a{color:inherit}ul{list-style:none;margin:0;padding:0}
.tabs{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}button{font:inherit;text-align:left;background:var(--card);border:2px solid var(--line);padding:10px;display:flex;gap:9px;cursor:pointer;color:var(--ink);line-height:1.25;font-weight:600;font-size:15px}
button i{flex:none;width:13px;height:13px;margin-top:3px;transform:rotate(45deg);background:var(--green)}button.conflict i{background:var(--red)}button.look i{background:#f2c500;outline:1.5px solid var(--ink)}
button small{display:block;font-weight:400;color:var(--soft)}button[aria-selected=true]{border-color:var(--ink);box-shadow:inset 0 -5px var(--ink)}button:focus-visible,a:focus-visible{outline:3px solid #1760c4;outline-offset:2px}
.sheet,.box{background:var(--card);border:2px solid var(--ink);padding:22px;margin-top:12px}.sheet[hidden]{display:none}
.three{display:grid;grid-template-columns:1fr 74px 1fr 74px 1fr;align-items:stretch}.cell{border:1px solid var(--line);padding:14px;min-width:0}.ship{display:flex;gap:12px;align-items:center;overflow-wrap:anywhere}.dia{width:64px;flex:none}
.join{display:flex;flex-direction:column;align-items:center;justify-content:center;color:var(--green)}.join.bad{color:var(--red)}.join span{font-size:34px;font-weight:700;line-height:1}.join.none{visibility:hidden}
.notes{margin-top:18px}.notes li{display:flex;gap:14px;padding:12px 0;border-top:1px solid var(--line)}.notes p{margin:2px 0 0}.law{font-size:14px;color:var(--soft)}
.tag{flex:none;width:76px;text-align:center;align-self:flex-start;font-size:14px;font-weight:700;color:#fff;background:var(--green);padding:2px 0}.conflict .tag{background:var(--red)}.look .tag{background:#f2c500;color:var(--ink)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:34px}.two .notes{margin-top:0}table{border-collapse:collapse;width:100%;margin-bottom:12px}th,td{text-align:left;padding:8px 10px 8px 0;border-top:1px solid var(--line);vertical-align:middle}thead th,thead td{border:0;font-size:14px;color:var(--soft)}tbody th{font-weight:500}
.bars th[scope=row]{width:38%}.bars{margin-bottom:28px;table-layout:fixed}.bar{position:relative;background:#e3e8ea;height:28px}.bar i{position:absolute;inset:0 auto 0 0;background:#f2c500}.bar.them i{background:#b4bfc4}.bar span{position:relative;font-size:14px;padding-left:8px;line-height:28px;font-variant-numeric:tabular-nums;white-space:nowrap}
footer{padding:26px 0 50px;font-size:14px;color:var(--soft)}
@media(max-width:820px){.tabs{grid-template-columns:repeat(2,1fr)}.three,.two{grid-template-columns:1fr}.join{flex-direction:row;gap:10px;padding:8px}.join.none{display:none}.sheet,.box{padding:16px}.bars th[scope=row]{width:auto}
.bars,.bars tbody,.bars tr,.bars td,.bars th{display:block}.bars thead{display:none}.bars td{border:0;padding:3px 0}.bars td:before{font-size:13px;color:var(--soft);content:"sdscheck"}.bars td:last-child:before{content:"simple check"}.notes li{gap:10px}}
"""
JS = """
const tabs=[...document.querySelectorAll('[role=tab]')],show=t=>tabs.forEach(b=>{const on=b===t;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=!on});
tabs.forEach((b,i)=>{b.onclick=()=>show(b);b.onkeydown=k=>{const d={ArrowRight:1,ArrowLeft:-1}[k.key];if(d){const n=tabs[(i+d+tabs.length)%tabs.length];show(n);n.focus()}}});show(tabs[0]);
"""


def run(out):
    table = Table.load(HERE / "table_extract.json")
    made = [panel(n, table) for n in ORDER]
    page = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>sdscheck: safety data sheets that contradict themselves</title><style>{CSS}</style></head><body>
<header><div><p class=name>sdscheck</p><h1>Does this safety sheet agree with itself?</h1><p>A safety data sheet lists a product's hazards in section 2 and how to ship it in section 14. sdscheck compares the two, then checks section 14 against the US hazardous materials table.</p></div></header>
<main><h2>Six made-up sheets</h2><div class=tabs role=tablist aria-label="Sheets">{''.join(t for t, _ in made)}</div>{''.join(p for _, p in made)}
<h2>One sheet, two dates</h2><div class=box>{revision()}</div>
<h2>How well it works</h2><div class=box>{study()}</div>
<footer>All sheets, products and customers on this page are made up. The results come from real public sheets. Federal table as of {DATE}. No language model is used. Not legal, tax or medical advice.</footer></main><script>{JS}</script></body></html>"""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"wrote {out}")
    return 0
