"""Pins for the shop (bgameworld.com/shop/), on their own Pinterest board: "Printable Puzzle Packs".

Every product gets two Pin designs (Pinterest likes fresh pictures for the same page):
  packs   - "fan": the photo cover over two sample pages, on the shop's Christmas navy
          - "inside": one sample page up close, on cream paper
  bundle  - "fan" of the four covers / a 2x2 grid with the saving
  kids    - the product picture on its theme colour (Christmas red, ocean teal) / on white with the age up top
Each Pin links to its product on the shop page (/shop/#<id> scrolls to it), tagged utm_campaign=shop.

Schedule: twice a day (08:00, 20:00 UTC): Christmas products 21-31 Dec, then the Ocean ones 1-4 Jan.
The Pins join src/pins.json with board "shop"; src/pins.js serves them at /feed/pins/shop.xml only
(the puzzle feeds, all.xml included, leave them out).

    python3 shop_pins.py       # renders social/shoppin/<id>.jpg and adds the Pins to src/pins.json
"""
import json, re, subprocess, pathlib, tempfile, datetime as dt
from playwright.sync_api import sync_playwright
import design as d
import themes

SITE = d.SITE
OUT = SITE / "social" / "shoppin"
IMG = SITE / "shop" / "img"
E = d.e

def products():
    """The shop's own product lists, read from shop/index.html so prices and wording always match."""
    src = (SITE / "shop/index.html").read_text()
    js = "\n".join(re.search(rf"const {n} = .*?\n  \]?;?\n", src, re.S).group(0) if n != "BUNDLE" else re.search(r"const BUNDLE = \{.*?\};", src).group(0)
                   for n in ("PRODUCTS", "BUNDLE", "KIDS"))
    js = js.replace("const ", "var ") + "\nconsole.log(JSON.stringify({PRODUCTS, BUNDLE, KIDS}));"
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)

NAVY = f"""background:radial-gradient(130% 75% at 50% 0%,#1E3270 0%,#0F1D48 52%,#091333 100%)"""
CSS = f"""{d.FONT}
*{{box-sizing:border-box}}html,body{{margin:0}}
.p{{position:relative;width:500px;height:750px;overflow:hidden;font-family:"Libre Franklin",sans-serif}}
.snow::before{{content:"";position:absolute;inset:0;background-image:{themes.SNOW};background-size:140px 140px;opacity:.5;pointer-events:none}}
.lights{{position:absolute;left:0;top:0;z-index:3}}
.lab{{display:inline-block;font:800 12.5px/1 "Libre Franklin";letter-spacing:.15em;text-transform:uppercase;padding:8px 12px;border-radius:999px}}
h1{{margin:12px 0 0;font:700 40px/1.03 "Zilla Slab",serif;letter-spacing:-.015em}}
.sub{{margin:8px 0 0;font:600 17px/1.35 "Libre Franklin"}}
.cta{{position:absolute;left:28px;right:28px;bottom:26px;display:flex;align-items:center;justify-content:space-between;gap:12px;z-index:4}}
.cta img{{height:38px;width:auto}}
.pill{{font:800 16px/1 "Libre Franklin";padding:14px 18px;border-radius:999px;white-space:nowrap}}
.price{{position:absolute;z-index:5;width:96px;height:96px;border-radius:50%;display:grid;place-items:center;text-align:center;transform:rotate(8deg);
  font:700 34px/1 "Zilla Slab",serif;box-shadow:0 8px 20px rgba(0,0,0,.35)}}
.price small{{display:block;font:800 11px/1 "Libre Franklin";letter-spacing:.1em;text-transform:uppercase;margin-top:4px}}
.chips{{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}}
.chips span{{font:700 13px/1 "Libre Franklin";padding:8px 11px;border-radius:999px}}
.sheet{{position:absolute;border-radius:6px;box-shadow:0 14px 34px rgba(0,0,0,.45);background:#fff}}
/* navy fan */
.fan{{{NAVY};color:#fff;padding:52px 28px 0}}
.fan .lab{{background:#F4C95D;color:#0F1D48}}
.fan .sub{{color:#C9D4F2}}
.fan .chips span{{background:rgba(255,255,255,.1);color:#fff;border:1px solid rgba(255,255,255,.25)}}
.fan .pill{{background:#D7263D;color:#fff;box-shadow:0 6px 20px rgba(215,38,61,.5)}}
.fan .price{{background:#F4C95D;color:#0F1D48}}
/* cream inside */
.inside{{background:#F6EFDD;color:#1D2B4F;padding:34px 28px 0}}
.inside .lab{{background:#1D2B4F;color:#F6EFDD}}
.inside .sub{{color:#4B5675}}
.inside .chips span{{background:#fff;color:#1D2B4F;border:1.5px solid #1D2B4F}}
.inside .pill{{background:#1D2B4F;color:#fff}}
.inside .price{{background:#D7263D;color:#fff}}
/* kids */
.kid{{color:#fff;padding:34px 28px 0}}
.kid.christmas{{background:radial-gradient(120% 80% at 50% 0%,#E8434F 0%,#C81F2D 60%,#A3121F 100%)}}
.kid.ocean{{background:radial-gradient(120% 80% at 50% 0%,#3CC6D9 0%,#1A9DBB 55%,#11789A 100%)}}
.kid .lab{{background:#fff;color:#121212}}
.kid h1{{font:400 38px/1.05 "Archivo Black",sans-serif;text-shadow:0 3px 0 rgba(0,0,0,.18)}}
.kid .sub{{color:#fff;opacity:.92}}
.kid .card{{position:absolute;left:24px;right:24px;border-radius:18px;overflow:hidden;background:#fff;box-shadow:0 14px 34px rgba(0,0,0,.3);border:5px solid #fff}}
.kid .card img{{display:block;width:100%;height:auto}}
.kid ul{{position:absolute;left:30px;right:30px;margin:0;padding:0;list-style:none;font:600 16px/1.35 "Libre Franklin";color:#fff}}
.kid li{{padding-left:24px;position:relative;margin:0 0 7px}}.kid li::before{{content:"✓";position:absolute;left:0;font-weight:800;color:#FFD23F}}
.kid .pill{{background:#FFD23F;color:#121212}}
.kid .price{{background:#FFD23F;color:#121212}}
.kidw{{background:#FFFDF8;color:#121212;padding:0}}
.kidw .top{{height:300px;overflow:hidden}}.kidw .top img{{width:100%;height:100%;object-fit:cover;display:block}}
.kidw .txt{{padding:22px 28px 0}}
.kidw .lab{{color:#fff}}.kidw.christmas .lab{{background:#C81F2D}}.kidw.ocean .lab{{background:#1A9DBB}}
.kidw h1{{font:400 34px/1.06 "Archivo Black",sans-serif}}
.kidw .sub{{color:#4A4A4A;font-weight:500}}
.kidw .pill{{color:#fff}}.kidw.christmas .pill{{background:#C81F2D}}.kidw.ocean .pill{{background:#1A9DBB}}
.kidw .price{{background:#FFD23F;color:#121212}}
"""
LOGO = f'<img src="file://{SITE}/logo.webp" alt="">'

def img(name): return f"file://{IMG / name}"

def pack_fan(p):
    return f"""<div class="p fan snow">{themes._lights(500)}<span class="lab">Printable PDF</span><h1>{E(p['name'])}</h1>
<p class="sub">{E(p['tag'][0].upper() + p['tag'][1:])}, easy to hard, with answer keys.</p>
<img class="sheet" src="{img(p['id'] + '-3.jpg')}" style="width:214px;left:236px;top:330px;transform:rotate(9deg)">
<img class="sheet" src="{img(p['id'] + '-1.jpg')}" style="width:214px;left:50px;top:336px;transform:rotate(-9deg)">
<img class="sheet" src="{img(p['id'] + '-cover.jpg')}" style="width:250px;left:125px;top:282px;transform:rotate(-1.5deg)">
<div class="price" style="right:30px;top:250px">${p['price']}<small>PDF</small></div>
<div class="cta">{LOGO}<span class="pill">Instant download</span></div></div>"""

def pack_inside(p):
    return f"""<div class="p inside"><span class="lab">Look inside</span><h1>{E(p['name'])}</h1>
<div class="chips"><span>Easy</span><span>Medium</span><span>Hard</span><span>Answer keys</span></div>
<img class="sheet" src="{img(p['id'] + '-2.jpg')}" style="width:318px;left:91px;top:214px;transform:rotate(2deg);box-shadow:0 16px 40px rgba(29,43,79,.35)">
<div class="price" style="right:26px;top:196px">${p['price']}<small>PDF</small></div>
<div class="cta">{LOGO}<span class="pill">Print at home or solve on screen</span></div></div>"""

def bundle_fan(b, packs):
    covers = ["christmas-word-ladders", "kids-christmas-activity-pack", "large-print-christmas-word-search", "christmas-puzzle-pack"]
    total = sum(p["price"] for p in packs if p["id"] in covers)
    fan = "".join(f'<img class="sheet" src="{img(c + "-cover.jpg")}" style="width:190px;left:{38 + i * 76}px;top:{318 + abs(i - 1.5) * 14}px;transform:rotate({-12 + i * 8}deg)">'
                  for i, c in enumerate(covers))
    return f"""<div class="p fan snow">{themes._lights(500)}<span class="lab">Best value</span><h1>4 Christmas puzzle packs for ${b['price']}</h1>
<p class="sub">Puzzle Pack, Large Print, Kids Activity Pack and Word Ladders. 600 printable pages, easy to hard.</p>
{fan}<div class="price" style="right:24px;top:268px;background:#D7263D;color:#fff">${b['price']}<small><s>${total}</s></small></div>
<div class="cta">{LOGO}<span class="pill">Save ${total - b['price']} · Instant download</span></div></div>""", total

def bundle_grid(b, total):
    covers = ["christmas-puzzle-pack", "large-print-christmas-word-search", "kids-christmas-activity-pack", "christmas-word-ladders"]
    grid = "".join(f'<img class="sheet" src="{img(c + "-cover.jpg")}" style="width:178px;left:{66 + (i % 2) * 190}px;top:{214 + (i // 2) * 238}px;transform:rotate({(-2, 2, 2, -2)[i]}deg)">'
                   for i, c in enumerate(covers))
    return f"""<div class="p inside"><span class="lab">The Christmas Bundle</span><h1>Four packs. One price.</h1>
<div class="chips"><span>Grown-ups</span><span>Large print</span><span>Kids 6-10</span><span>Word ladders</span></div>
{grid}<div class="price" style="right:22px;top:190px">${b['price']}<small><s>${total}</s></small></div>
<div class="cta">{LOGO}<span class="pill">Save ${total - b['price']} today</span></div></div>"""

def bullets(line):
    """The product line split into short, true points ('24 pages of holiday fun: a, b and c' -> bullets)."""
    head, _, rest = line.partition(":")
    pts = [head.strip().rstrip(".")]
    if rest:
        rest = rest.strip().rstrip(".")
        pts += [x.strip() for x in re.split(r",\s*(?:and\s+)?|\s+and\s+", rest.split(", all in")[0]) if x.strip()][:3]
    return pts[:4]

def kid_color(p):
    pts = "".join(f"<li>{E(x[0].upper() + x[1:])}</li>" for x in bullets(p["line"]))
    return f"""<div class="p kid {p['theme']}"><span class="lab">{E(p['age'])}</span><h1>{E(p['name'])}</h1>
<p class="sub">Printable PDF · US Letter + A4 · Instant download</p>
<div class="card" style="top:232px"><img src="{img('pr-' + p['id'] + '.jpg')}"></div>
<div class="price" style="right:16px;top:200px">${p['price']}<small>PDF</small></div>
<ul style="top:500px">{pts}</ul>
<div class="cta">{LOGO}<span class="pill">Print at home</span></div></div>"""

def kid_white(p):
    hook = "Screen-free holiday fun" if p["theme"] == "christmas" else "Screen-free fun under the sea"
    return f"""<div class="p kidw {p['theme']}"><div class="top"><img src="{img('pr-' + p['id'] + '.jpg')}"></div>
<div class="txt"><span class="lab">{E(hook)}</span><h1>{E(p['name'])}</h1><p class="sub">{E(p['line'])}</p></div>
<div class="price" style="right:22px;top:254px">${p['price']}<small>PDF</small></div>
<div class="cta">{LOGO}<span class="pill">{E(p['age'])} · Print at home</span></div></div>"""

# ------------------------------------------------------------------ titles and descriptions (what Pinterest search reads)
KEYS = {"christmas-word-search-book": "Christmas word search printable, puzzle book for adults, winter word search",
        "christmas-puzzle-pack": "Christmas puzzles for adults, word scramble, word ladder, printable puzzle pack",
        "large-print-christmas-word-search": "large print word search, puzzles for seniors, Christmas word search printable",
        "kids-christmas-activity-pack": "kids Christmas activities, word search for kids, Christmas printables for kids",
        "christmas-word-ladders": "word ladder puzzles, Christmas word games, brain teasers printable",
        "christmas-bundle": "Christmas puzzle bundle, printable puzzle books, Christmas word search printable"}
def pin_text(p, kind):
    if kind == "bundle":
        title = f"Christmas Puzzle Bundle: 4 Printable Packs, 600 Pages, ${p['price']}"
        desc = ("Four printable Christmas puzzle packs in one download: Christmas Puzzle Pack, Large Print Christmas Word Search, "
                "Kids Christmas Activity Pack and Christmas Word Ladders. Easy, medium and hard puzzles with answer keys. "
                f"Print at home or solve on screen. {KEYS['christmas-bundle']}.")
    elif "theme" in p:
        title = f"{p['name']}: Printable PDF, {p['age']}"
        desc = f"{p['line']} Printable PDF, US Letter and A4, instant download. Screen-free fun for kids at home or in class. {p['name']} printable."
    else:
        tag = " ".join(w if w in ("to", "and") else w[0].upper() + w[1:] for w in p["tag"].split())
        title = f"{p['name']}: {tag}, Printable PDF"
        desc = f"{p['line']} Answer keys included. Instant PDF download: print at home or solve on screen. {KEYS[p['id']]}."
    assert len(title) <= 100 and len(desc) <= 500, (title, len(desc))
    return title, desc

def link(prod_id, pid):
    return f"https://bgameworld.com/shop/?utm_source=pinterest&utm_medium=social&utm_campaign=shop&utm_content={pid}#{prod_id}"

def plan():
    S = products(); packs = {p["id"]: p for p in S["PRODUCTS"]}; kids = {p["id"]: p for p in S["KIDS"]}; b = S["BUNDLE"]
    fan_b, total = bundle_fan(b, S["PRODUCTS"])
    xmas_kids = [k for k in kids.values() if k["theme"] == "christmas"]; ocean = [k for k in kids.values() if k["theme"] == "ocean"]
    P = list(packs.values())
    first = [("christmas-bundle", "bundle", fan_b)]
    for pk, kd in zip(P, xmas_kids):
        first += [(pk["id"], "pack", pack_fan(pk)), (kd["id"], "kid", kid_color(kd))]
    second = [("christmas-bundle", "bundle", bundle_grid(b, total))]
    for pk, kd in zip(P, xmas_kids):
        second += [(pk["id"], "pack", pack_inside(pk)), (kd["id"], "kid", kid_white(kd))]
    xmas = first + second
    oc = [(k["id"], "kid", kid_color(k)) for k in ocean] + [(k["id"], "kid", kid_white(k)) for k in ocean]
    slots = [dt.datetime(2026, 12, 21, 8, tzinfo=dt.timezone.utc) + dt.timedelta(hours=12 * i) for i in range(len(xmas))]
    assert slots[-1] < dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc), slots[-1]
    oslots = [dt.datetime(2027, 1, 1, 8, tzinfo=dt.timezone.utc) + dt.timedelta(hours=12 * i) for i in range(len(oc))]
    rows = []
    for k, ((prod, kind, html), at) in enumerate(zip(xmas + oc, slots + oslots)):
        pid = f"s{k + 1:03d}"
        src = b if prod == "christmas-bundle" else packs.get(prod) or kids[prod]
        title, desc = pin_text(src, kind)
        rows.append(dict(id=pid, at=at.strftime("%Y-%m-%dT%H:%M:%SZ"), product=prod, html=html, title=title, desc=desc))
    return rows

CHECK = """() => { const c = document.querySelector('.p').getBoundingClientRect(), bad = [];
  for (const el of document.querySelectorAll('h1, .sub, .chips, .cta, .price, .sheet, .card, ul, .txt')) {
    const r = el.getBoundingClientRect();
    if (r.right > c.right + 1 || r.left < c.left - 1 || r.bottom > c.bottom - 6) bad.push(el.className || el.tagName); }
  const t = document.querySelector('.sub, .chips'), first = document.querySelector('.sheet, .card, .top');
  if (t && first && !document.querySelector('.kidw') && t.getBoundingClientRect().bottom > first.getBoundingClientRect().top - 4) bad.push('text runs into the picture');
  const u = document.querySelector('ul'), cta = document.querySelector('.cta');
  if (u && u.getBoundingClientRect().bottom > cta.getBoundingClientRect().top - 6) bad.push('list runs into the button');
  const s = document.querySelector('.kidw .sub'); if (s && s.getBoundingClientRect().bottom > cta.getBoundingClientRect().top - 8) bad.push('text runs into the button');
  return bad; }"""

def render(rows):
    OUT.mkdir(parents=True, exist_ok=True); tmp = pathlib.Path(tempfile.mkdtemp()); bad = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 500, "height": 750}, device_scale_factor=2)
        for r in rows:
            f = tmp / f"{r['id']}.html"; f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{r["html"]}</body></html>')
            pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
            x = pg.evaluate(CHECK)
            if x: bad[r["id"]] = x
            pg.locator(".p").screenshot(path=str(OUT / f"{r['id']}.jpg"), type="jpeg", quality=88)
        b.close()
    return bad

def main():
    import pins_index
    rows = plan()
    bad = render(rows)
    for k, v in bad.items(): print("LAYOUT", k, v)
    if bad: raise SystemExit("fix the layout problems above; nothing written")
    path = SITE / "src/pins.json"
    pins = [x for x in json.loads(path.read_text()) if x.get("board") != "shop"]
    for r in rows:
        pins.append({"id": r["id"], "at": r["at"], "board": "shop", "game": "shop", "title": r["title"], "description": r["desc"],
                     "link": link(r["product"], r["id"]), "image": f"https://bgameworld.com/social/shoppin/{r['id']}.jpg",
                     "bytes": (OUT / f"{r['id']}.jpg").stat().st_size})
    pins.sort(key=lambda x: x["at"])
    path.write_text(json.dumps(pins, indent=1, ensure_ascii=False))
    pins_index.build()
    print(f"{len(rows)} shop Pins, {rows[0]['at']} -> {rows[-1]['at']}")

if __name__ == "__main__":
    main()
