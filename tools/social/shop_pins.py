"""Pins for the shop (bgameworld.com/shop/), on their own Pinterest board: "Printable Puzzle Packs".

Every product gets four Pin designs (Pinterest likes fresh pictures for the same page), among them:
  packs   - "fan": the photo cover over two sample pages, on the shop's Christmas navy
          - "inside": one sample page up close, on cream paper
  bundle  - "fan" of the four covers / a 2x2 grid with the saving
  kids    - the product picture on its theme colour (Christmas red, ocean teal) / on white with the age up top
Each Pin links to its product on the shop page (/shop/#<id> scrolls to it), tagged utm_campaign=shop.

Schedule: four a day (06, 12, 18, 23 UTC): Christmas products 21-31 Dec (44 Pins), then the Ocean ones 1-4 Jan (16).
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
/* red levels */
.red{{background:radial-gradient(120% 80% at 50% 0%,#E8434F 0%,#C81F2D 60%,#9E1220 100%);color:#fff;padding:52px 28px 0}}
.red .lab{{background:#fff;color:#C81F2D}}.red .sub{{color:#FFE3E5}}
.red .lvl{{position:absolute;z-index:4;font:800 12px/1 "Libre Franklin";letter-spacing:.12em;text-transform:uppercase;padding:7px 10px;border-radius:999px;background:#fff;color:#C81F2D;transform:translateX(-50%)}}
.red .pill{{background:#FFD23F;color:#121212}}.red .price{{background:#FFD23F;color:#121212}}
/* pine photo */
.pine{{background:radial-gradient(120% 80% at 50% 0%,#2E7D5B 0%,#1E5C46 55%,#123D2F 100%);color:#fff;padding:52px 28px 0}}
.pine .lab{{background:#F4C95D;color:#123D2F}}.pine .sub{{color:#D8EFE4}}
.pine .pill{{background:#D7263D;color:#fff}}.pine .price{{background:#F4C95D;color:#123D2F}}
.pine ul{{position:absolute;left:30px;right:30px;margin:0;padding:0;list-style:none;font:600 16px/1.35 "Libre Franklin"}}
.pine li{{padding-left:24px;position:relative;margin:0 0 8px}}.pine li::before{{content:"✓";position:absolute;left:0;font-weight:800;color:#F4C95D}}
/* cream checklist */
.list{{background:#F6EFDD;color:#1D2B4F;padding:34px 28px 0}}
.list .lab{{background:#C81F2D;color:#fff}}
.list .rows{{position:absolute;left:28px;right:28px;top:210px;margin:0;padding:0;list-style:none}}
.list .rows li{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 0;border-bottom:1.5px dashed #1D2B4F;font:700 18px/1.2 "Libre Franklin"}}
.list .rows li span{{font:700 20px/1 "Zilla Slab",serif;color:#4B5675;text-decoration:line-through}}
.list .tot{{position:absolute;left:28px;right:28px;top:470px;display:flex;justify-content:space-between;align-items:baseline;font:700 22px/1 "Zilla Slab",serif}}
.list .tot b{{font-size:54px;color:#C81F2D}}
.list .pill{{background:#1D2B4F;color:#fff}}
/* kids: tilted card on the theme colour, kids: cream checklist */
.kidt{{color:#fff;padding:40px 28px 0;text-align:center}}
.kidt.christmas{{background:radial-gradient(120% 80% at 50% 0%,#2E7D5B 0%,#1E5C46 60%,#123D2F 100%)}}
.kidt.ocean{{background:radial-gradient(120% 80% at 50% 0%,#5B8DEF 0%,#3A66C9 60%,#26489A 100%)}}
.kidt h1{{font:400 44px/1.02 "Archivo Black",sans-serif;text-shadow:0 3px 0 rgba(0,0,0,.18)}}
.kidt .lab{{background:#FFD23F;color:#121212}}.kidt .sub{{color:#fff;opacity:.92}}
.kidt .card{{position:absolute;left:30px;right:30px;border-radius:18px;overflow:hidden;background:#fff;border:6px solid #fff;box-shadow:0 18px 40px rgba(0,0,0,.35);transform:rotate(-3deg)}}
.kidt .card img{{display:block;width:100%;height:auto}}
.kidt .pill{{background:#FFD23F;color:#121212}}.kidt .price{{background:#fff;color:#121212}}
.kidc{{background:#FFFDF8;color:#121212;padding:34px 28px 0;border:10px solid var(--k)}}
.kidc.christmas{{--k:#C81F2D}}.kidc.ocean{{--k:#1A9DBB}}
.kidc .lab{{background:var(--k);color:#fff}}
.kidc h1{{font:400 32px/1.06 "Archivo Black",sans-serif}}
.kidc .card{{position:absolute;left:24px;right:24px;border-radius:14px;overflow:hidden;border:3px solid #121212}}
.kidc .card img{{display:block;width:100%;height:auto}}
.kidc ul{{position:absolute;left:26px;right:26px;margin:0;padding:0;list-style:none;font:600 16px/1.35 "Libre Franklin"}}
.kidc li{{padding-left:26px;position:relative;margin:0 0 8px}}.kidc li::before{{content:"☐";position:absolute;left:0;font-weight:800;color:var(--k)}}
.kidc .pill{{background:var(--k);color:#fff}}.kidc .price{{background:#FFD23F;color:#121212}}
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

HOOK = {"christmas-word-search-book": "A cozy puzzle book for the holidays",
        "christmas-puzzle-pack": "Christmas puzzles for grown-ups",
        "large-print-christmas-word-search": "Big, clear letters. Easy on the eyes.",
        "kids-christmas-activity-pack": "Keep the kids busy over the holidays",
        "christmas-word-ladders": "900 word ladders for word lovers"}
WHAT = {"christmas-word-search-book": ["150 word searches", "Christmas and winter themes", "Grids from 13 x 13 to 17 x 17"],
        "christmas-puzzle-pack": ["74 word searches", "44 word scrambles", "32 sheets of word ladders"],
        "large-print-christmas-word-search": ["150 large print word searches", "Grids from 10 x 10 to 13 x 13", "Great for seniors"],
        "kids-christmas-activity-pack": ["104 word searches", "46 word scrambles", "For ages 6 to 10"],
        "christmas-word-ladders": ["900 ladders on 150 pages", "From 3 moves up to 7", "Change one letter at a time"]}

def pack_levels(p):
    pages = "".join(f'<img class="sheet" src="{img(p["id"] + f"-{k}.jpg")}" style="width:142px;left:{28 + (k - 1) * 151}px;top:{300 + (k == 2) * -14}px;transform:rotate({(-4, 0, 4)[k - 1]}deg)">'
                    f'<span class="lvl" style="left:{99 + (k - 1) * 151}px;top:{500 + (k == 2) * -14}px">{("Easy", "Medium", "Hard")[k - 1]}</span>' for k in (1, 2, 3))
    return f"""<div class="p red snow">{themes._lights(500)}<span class="lab">{E(p['name'])}</span><h1>Easy, medium or hard?</h1>
<p class="sub">All three are inside: {E(p['tag'])}, from a gentle warm-up to a real challenge.</p>
{pages}<div class="price" style="right:24px;top:556px">${p['price']}<small>PDF</small></div>
<div class="cta">{LOGO}<span class="pill">Answer keys included</span></div></div>"""

def pack_photo(p):
    pts = "".join(f"<li>{E(x)}</li>" for x in WHAT[p["id"]])
    return f"""<div class="p pine snow">{themes._lights(500)}<span class="lab">Printable PDF</span><h1>{E(HOOK[p['id']])}</h1>
<img class="sheet" src="{img(p['id'] + '-cover.jpg')}" style="width:230px;left:30px;top:250px;transform:rotate(-4deg)">
<div class="price" style="left:200px;top:226px">${p['price']}<small>PDF</small></div>
<ul style="left:286px;top:300px;right:24px">{pts}<li>Answer keys</li></ul>
<div class="cta">{LOGO}<span class="pill">{E(p['name'])}</span></div></div>"""

def bundle_gift(b, total):
    covers = ["christmas-puzzle-pack", "large-print-christmas-word-search", "kids-christmas-activity-pack", "christmas-word-ladders"]
    fan = "".join(f'<img class="sheet" src="{img(c + "-cover.jpg")}" style="width:180px;left:{40 + i * 74}px;top:{300 + abs(i - 1.5) * 12}px;transform:rotate({-10 + i * 7}deg)">'
                  for i, c in enumerate(covers))
    return f"""<div class="p pine snow">{themes._lights(500)}<span class="lab">Last-minute gift</span><h1>A Christmas gift that arrives in seconds</h1>
<p class="sub">4 printable puzzle packs for the whole family. Buy, download, print. No shipping.</p>
{fan}<div class="price" style="right:24px;top:262px;background:#D7263D;color:#fff">${b['price']}<small><s>${total}</s></small></div>
<div class="cta">{LOGO}<span class="pill">Instant download</span></div></div>"""

def bundle_list(b, packs, total):
    names = ["christmas-puzzle-pack", "large-print-christmas-word-search", "kids-christmas-activity-pack", "christmas-word-ladders"]
    rows = "".join(f"<li>{E(packs[n]['name'])}<span>${packs[n]['price']}</span></li>" for n in names)
    return f"""<div class="p list"><span class="lab">Christmas Bundle</span><h1>Everything in one download</h1>
<p class="sub" style="color:#4B5675">Four printable packs, easy to hard, answer keys in every one.</p>
<ul class="rows">{rows}</ul><div class="tot"><span>All four, <s style="color:#4B5675">${total}</s></span><b>${b['price']}</b></div>
<div class="cta">{LOGO}<span class="pill">Save ${total - b['price']} · Instant download</span></div></div>"""

def kid_tilt(p):
    hook = "Holiday boredom buster!" if p["theme"] == "christmas" else "Ocean fun for little explorers!"
    return f"""<div class="p kidt {p['theme']} snow"><span class="lab">{E(p['age'])}</span><h1>{E(hook)}</h1>
<p class="sub">{E(p['name'])} · printable PDF</p>
<div class="card" style="top:300px"><img src="{img('pr-' + p['id'] + '.jpg')}"></div>
<div class="price" style="right:18px;top:262px">${p['price']}<small>PDF</small></div>
<div class="cta">{LOGO}<span class="pill">Download, print, play</span></div></div>"""

def kid_check(p):
    pts = "".join(f"<li>{E(x[0].upper() + x[1:])}</li>" for x in bullets(p["line"])[:3]) + "<li>US Letter and A4</li>"
    return f"""<div class="p kidc {p['theme']}"><span class="lab">Printable for kids</span><h1>{E(p['name'])}</h1>
<div class="card" style="top:176px"><img src="{img('pr-' + p['id'] + '.jpg')}"></div>
<div class="price" style="right:14px;top:150px">${p['price']}<small>PDF</small></div>
<ul style="top:438px">{pts}</ul>
<div class="cta">{LOGO}<span class="pill">{E(p['age'])}</span></div></div>"""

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

SLOTS = (6, 12, 18, 23)       # UTC: four a day

def plan():
    S = products(); packs = {p["id"]: p for p in S["PRODUCTS"]}; kids = {p["id"]: p for p in S["KIDS"]}; b = S["BUNDLE"]
    fan_b, total = bundle_fan(b, S["PRODUCTS"])
    xmas_kids = [k for k in kids.values() if k["theme"] == "christmas"]; ocean = [k for k in kids.values() if k["theme"] == "ocean"]
    P = list(packs.values())
    rounds = [  # every product once per round; the gift Pin goes out before Christmas
        (fan_b, pack_fan, kid_color), (bundle_gift(b, total), pack_inside, kid_white),
        (bundle_grid(b, total), pack_levels, kid_tilt), (bundle_list(b, packs, total), pack_photo, kid_check)]
    xmas = []
    for bundle_html, pack_f, kid_f in rounds:
        xmas.append(("christmas-bundle", "bundle", bundle_html))
        for pk, kd in zip(P, xmas_kids):
            xmas += [(pk["id"], "pack", pack_f(pk)), (kd["id"], "kid", kid_f(kd))]
    oc = [(k["id"], "kid", f(k)) for f in (kid_color, kid_white, kid_tilt, kid_check) for k in ocean]
    day0, ocean0 = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    slots = [day0 + dt.timedelta(days=i // 4, hours=SLOTS[i % 4]) for i in range(len(xmas))]
    oslots = [ocean0 + dt.timedelta(days=i // 4, hours=SLOTS[i % 4]) for i in range(len(oc))]
    assert slots[-1] < ocean0, slots[-1]
    gift = next(i for i, x in enumerate(xmas) if "Last-minute gift" in x[2])
    assert slots[gift] < dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc), slots[gift]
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
    pins = [x for x in json.loads(path.read_text()) if x.get("board") != "shop" or x.get("game") == "pass"]  # keep pass_pins.py's Pins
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
