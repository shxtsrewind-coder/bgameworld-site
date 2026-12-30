"""Pins for the Wordezy Ladder Pass (bgameworld.com/pass/): a few product Pins on the shop board.

They go to the "Printable Puzzle Packs" board feed (board "shop", game "pass"), one a day at 15:00 UTC,
and link to /pass/ tagged utm_campaign=ladder-pass. shop_pins.py keeps them when it rewrites the shop Pins.

    python3 pass_pins.py 2          # renders round 2 to social/shoppin/<id>.jpg and adds its Pins to src/pins.json
    python3 pass_pins.py 2 --dry    # renders only (look at the pictures first)
"""
import json, sys, pathlib, tempfile, datetime as dt
from playwright.sync_api import sync_playwright
import design as d

SITE = d.SITE
OUT = SITE / "social" / "shoppin"
E = d.e
FIRST_ID, FIRST_DAY, HOUR = 61, dt.datetime(2026, 12, 25, tzinfo=dt.timezone.utc), 15

MUG = """<svg class="mug" viewBox="0 0 120 130" xmlns="http://www.w3.org/2000/svg">
  <g fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="5" stroke-linecap="round">
    <path d="M38 34c-8-9 8-14 0-24"/><path d="M58 34c-8-9 8-14 0-24"/><path d="M78 34c-8-9 8-14 0-24"/></g>
  <path d="M96 62h6a14 14 0 0 1 0 28h-8" fill="none" stroke="#F4F1EA" stroke-width="8"/>
  <path d="M20 46h78v52a20 20 0 0 1-20 20H40a20 20 0 0 1-20-20z" fill="#F4F1EA"/>
  <path d="M20 46h78v10H20z" fill="#5B3A22"/>
  <path d="M34 74h48" stroke="#3D8B5A" stroke-width="7" stroke-linecap="round"/>
  <path d="M34 88h30" stroke="#F4D35E" stroke-width="7" stroke-linecap="round"/>
  <ellipse cx="59" cy="122" rx="44" ry="6" fill="#000" fill-opacity=".22"/></svg>"""

CSS = f"""{d.FONT}
*{{box-sizing:border-box;margin:0}}html,body{{margin:0}}
.p{{position:relative;width:500px;height:750px;overflow:hidden;font-family:"Libre Franklin",sans-serif}}
.lab{{display:inline-block;font:800 12.5px/1 "Libre Franklin";letter-spacing:.15em;text-transform:uppercase}}
h1{{font:700 50px/.98 "Zilla Slab",serif;letter-spacing:-.015em;margin-top:12px}}
.sub{{margin-top:12px;font:600 18px/1.35 "Libre Franklin"}}
.cta{{position:absolute;left:28px;right:28px;bottom:24px;display:flex;align-items:center;justify-content:space-between;gap:12px;z-index:6}}
.cta img{{height:36px;width:auto}}
.pill{{font:800 17px/1 "Libre Franklin";padding:15px 20px;border-radius:999px;white-space:nowrap}}
.tile{{display:inline-flex;align-items:center;justify-content:center;border-radius:9px;position:relative;
  font:700 30px/1 "Zilla Slab",serif;text-transform:uppercase;color:#3B2414;
  background:linear-gradient(160deg,#F7E3B8 0%,#E8C88E 55%,#D9B06E 100%);box-shadow:0 4px 0 #A87A41,0 7px 10px rgba(0,0,0,.3)}}
.tile::after{{content:"";position:absolute;inset:3px;border-radius:7px;border-top:2px solid rgba(255,255,255,.55)}}
.tile.ch{{background:linear-gradient(160deg,#FFF2C2,#F4D35E 60%,#E2B93B);box-shadow:0 4px 0 #B08A1E,0 7px 12px rgba(0,0,0,.3)}}
.tile.win{{color:#fff;background:linear-gradient(160deg,#6FC296,#3D8B5A 60%,#2F7148);box-shadow:0 4px 0 #1F5A39,0 7px 12px rgba(0,0,0,.3)}}
.row{{display:flex;gap:7px;justify-content:center}}
/* green felt with a wooden ladder */
.felt{{background:radial-gradient(ellipse 80% 55% at 50% 30%,#4E9B72 0%,#2F6B4F 50%,#1C4434 100%);color:#fff;padding:46px 32px 0}}
.felt::before{{content:"";position:absolute;inset:0;opacity:.1;background-image:radial-gradient(#fff 1px,transparent 1.2px);background-size:7px 7px}}
.felt .lab{{color:#F4D35E}}.felt h1{{text-shadow:0 4px 0 rgba(0,0,0,.18)}}.felt .sub{{color:#E6F2EA}}
.table{{position:absolute;left:0;right:0;bottom:0;height:128px;background:linear-gradient(#B97A45,#8E5A30);z-index:1}}
.table::before{{content:"";position:absolute;inset:0;opacity:.18;background:repeating-linear-gradient(90deg,transparent 0 22px,rgba(0,0,0,.35) 22px 23px,transparent 23px 61px,rgba(255,255,255,.25) 61px 62px)}}
.ladder{{position:absolute;left:44%;transform:translateX(-50%) rotate(-3deg);transform-origin:bottom center;z-index:2}}
.rail{{position:absolute;top:-22px;bottom:-8px;width:18px;border-radius:8px;background:linear-gradient(90deg,#7A4A24,#B5773F 45%,#8A5630);box-shadow:3px 4px 0 rgba(0,0,0,.25)}}
.rail.l{{left:0}}.rail.r{{right:0}}
.rung{{position:absolute;left:18px;right:18px;display:flex;justify-content:center;gap:7px}}
.mug{{position:absolute;right:18px;bottom:96px;width:80px;z-index:3}}
.felt .pill{{background:#F4D35E;color:#1C4434;box-shadow:0 5px 0 #C9A227}}
.spark{{position:absolute;color:#F4D35E;font:700 22px/1 serif;opacity:.9}}
/* cream checklist */
.cream{{background:#FBF6EA;color:#1D3B2C;padding:46px 32px 0;border:12px solid #2F6B4F}}
.cream .lab{{color:#2F6B4F}}
.cream ul{{list-style:none;padding:0;margin-top:26px}}
.cream li{{position:relative;padding:13px 0 13px 44px;border-bottom:1.5px dashed #C9BFA6;font:700 20px/1.25 "Libre Franklin"}}
.cream li::before{{content:"";position:absolute;left:0;top:10px;width:28px;height:28px;border-radius:50%;background:#3D8B5A}}
.cream li::after{{content:"";position:absolute;left:9px;top:16px;width:9px;height:14px;border:solid #fff;border-width:0 3.5px 3.5px 0;transform:rotate(40deg)}}
.cream .pill{{background:#2F6B4F;color:#fff}}
.badge{{position:absolute;right:26px;top:150px;width:108px;height:108px;border-radius:50%;background:#F4D35E;color:#1C4434;display:grid;place-items:center;text-align:center;
  transform:rotate(9deg);font:700 36px/1 "Zilla Slab",serif;box-shadow:0 8px 20px rgba(0,0,0,.2)}}
.badge small{{display:block;font:800 12px/1 "Libre Franklin";letter-spacing:.1em;text-transform:uppercase;margin-top:5px}}
/* navy levels */
.navy{{background:radial-gradient(130% 75% at 50% 0%,#1E3270 0%,#0F1D48 52%,#091333 100%);color:#fff;padding:46px 32px 0}}
.navy .lab{{color:#F4D35E}}.navy .sub{{color:#C9D4F2}}
.lvl{{margin-top:24px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.16);border-radius:16px;padding:14px 16px 16px}}
.lvl .hd{{display:flex;justify-content:space-between;align-items:baseline;font:800 14px/1 "Libre Franklin";letter-spacing:.12em;text-transform:uppercase;color:#F4D35E;margin-bottom:12px}}
.lvl .hd span{{color:#C9D4F2;letter-spacing:0;text-transform:none;font-weight:600;font-size:15px}}
.chain{{display:flex;align-items:center;justify-content:space-between;gap:6px}}
.chain .row{{gap:5px}}
.dots{{display:flex;gap:5px;flex:1;justify-content:center}}.dots i{{width:7px;height:7px;border-radius:50%;background:#F4D35E;opacity:.85}}
.navy .pill{{background:#D7263D;color:#fff;box-shadow:0 6px 20px rgba(215,38,61,.45)}}
/* paper: a solved ladder like the game's board */
.paper{{background:#F6F1E6;color:#1D2B4F;padding:46px 32px 0}}
.paper .lab{{color:#B5523B}}
.board{{margin:26px auto 0;width:300px;background:#fff;border:1px solid #E4DCCB;border-radius:18px;padding:18px 0 16px;box-shadow:0 12px 30px rgba(29,43,79,.12)}}
.board .row{{margin:0 0 8px}}
.flat{{width:46px;height:46px;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;font:700 25px/1 "Zilla Slab",serif;background:#EFE8D8;color:#1D2B4F}}
.flat.ch{{background:#F4D35E}}.flat.win{{background:#3D8B5A;color:#fff}}
.solved{{text-align:center;font:800 15px/1 "Libre Franklin";color:#3D8B5A;margin-top:6px}}
.paper .pill{{background:#3D8B5A;color:#fff}}
"""
LOGO = f'<img src="file://{SITE}/logo.webp" alt="">'

def tiles(word, size, cls=lambda i: "", fs=None):
    fs = fs or int(size * .54)
    return "".join(f'<span class="tile {cls(i)}" style="width:{size}px;height:{size}px;font-size:{fs}px">{E(c)}</span>' for i, c in enumerate(word))

def changed(prev, word):
    return next((i for i, (a, b) in enumerate(zip(prev, word)) if a != b), -1)

def ladder(words, size, gap, bottom):
    """words from the bottom rung up; the top rung is the finished word (green), each other rung marks the letter that changed."""
    n = len(words); w = 36 + len(words[0]) * size + (len(words[0]) - 1) * 7 + 40; h = n * size + (n - 1) * gap
    rungs = []
    for k, word in enumerate(words):
        top = (n - 1 - k) * (size + gap)
        ch = changed(words[k - 1], word) if k else -1
        cls = (lambda i: "win") if k == n - 1 else (lambda i, ch=ch: "ch" if i == ch else "")
        rungs.append(f'<div class="rung" style="top:{top}px">{tiles(word, size, cls)}</div>')
    return f'<div class="ladder" style="bottom:{bottom}px;width:{w}px;height:{h}px"><div class="rail l"></div><div class="rail r"></div>{"".join(rungs)}</div>'

def cta(text): return f'<div class="cta">{LOGO}<span class="pill">{E(text)}</span></div>'

def felt(label, h1, sub, words, size, gap, sparks):
    sp = "".join(f'<span class="spark" style="left:{x}px;top:{y}px;font-size:{s}px">✦</span>' for x, y, s in sparks)
    return (f'<div class="p felt"><span class="lab">{E(label)}</span><h1>{h1}</h1><p class="sub">{E(sub)}</p>{sp}'
            f'<div class="table"></div>{ladder(words, size, gap, 96)}{MUG}{cta("Get the Wordezy Ladder Pass")}</div>')

def checklist(h1="Play as many word ladders as you like", items=None, badge_top=150):
    items = items or ["Unlimited extra ladders, any time", "Easy, Medium and Hard", "Nearly 600 ladders to climb", "Hints when you're stuck", "Phone, tablet or computer"]
    return (f'<div class="p cream"><span class="lab">Wordezy Ladder Pass</span><h1 style="max-width:280px">{h1}</h1>'
            f'<div class="badge" style="top:{badge_top}px"><div>$4.99<small>once</small></div></div>'
            f'<ul>{"".join(f"<li>{E(i)}</li>" for i in items)}</ul>{cta("See the Wordezy Ladder Pass")}</div>')

def levels(h1="Pick your level", sub="Unlimited word ladders, from a quick 3-step climb to a 7-step brain-teaser.", rows=None):
    rows = rows or [("Easy", "pots", "pans", 3), ("Medium", "cats", "dogs", 5), ("Hard", "thin", "full", 7)]
    out = []
    for name, a, b, m in rows:
        out.append(f'<div class="lvl"><div class="hd">{name}<span>{m} moves</span></div><div class="chain">'
                   f'<div class="row">{tiles(a, 40)}</div><div class="dots">{"<i></i>" * (m - 1)}</div>'
                   f'<div class="row">{tiles(b, 40, lambda i: "win")}</div></div></div>')
    return (f'<div class="p navy"><span class="lab">Wordezy Ladder Pass</span><h1>{h1}</h1>'
            f'<p class="sub">{E(sub)}</p>{"".join(out)}'
            f'{cta("Unlimited · $4.99 once")}</div>')

def paper(h1="Finished today's ladder?", sub="Don't wait for tomorrow. Keep climbing with unlimited ladders.", words=None):
    words = words or ["cold", "cord", "word", "ward", "warm"]
    rows = []
    for k, w in enumerate(words):
        ch = changed(words[k - 1], w) if k else -1
        rows.append('<div class="row">' + "".join(
            f'<span class="flat {"win" if k == len(words) - 1 else "ch" if i == ch else ""}">{E(c.upper())}</span>' for i, c in enumerate(w)) + "</div>")
    return (f'<div class="p paper"><span class="lab">Wordezy Ladder Pass</span><h1>{E(h1)}</h1>'
            f'<p class="sub">{E(sub)}</p>'
            f'<div class="board">{"".join(rows)}<p class="solved">✓ Solved in {len(words) - 1} moves</p></div>{cta("Get the Wordezy Ladder Pass")}</div>')

KEYS = "Word ladder puzzles, word games for adults, brain games, online word game."
PINS = [
    (felt("Wordezy Ladder Pass", "Unlimited<br>Word Ladders", "Easy, Medium and Hard, for $4.99 once.",
          ["pots", "pets", "pens", "pans"], 56, 22, [(410, 250, 24), (60, 262, 16), (380, 300, 14)]),
     "Unlimited Word Ladder Puzzles: Easy, Medium and Hard",
     "Love word ladders? Change one letter at a time to climb from the first word to the last. The Wordezy Ladder Pass unlocks unlimited "
     "word ladder puzzles on BGameWorld in Easy, Medium and Hard, with hints when you're stuck. Play in your browser on phone, "
     f"tablet or computer. $4.99 one-time, no subscription. {KEYS}"),
    (checklist(),
     "Wordezy Ladder Pass: Unlimited Word Ladders for $4.99, One Time",
     "Play as many word ladders as you like: the Wordezy Ladder Pass unlocks unlimited extra ladders on BGameWorld in Easy, Medium and Hard, nearly 600 to climb, "
     f"and hints when you're stuck. Works on phone, tablet or computer, nothing to download. $4.99 once, no subscription. {KEYS}"),
    (levels(),
     "Word Ladder Puzzles in 3 Levels: Easy, Medium and Hard",
     "From a quick 3-move climb like POTS to PANS, to a 7-move brain-teaser like THIN to FULL. The Wordezy Ladder Pass gives you unlimited "
     f"word ladders at every level on BGameWorld. $4.99 one-time, play in your browser. {KEYS}"),
    (felt("Wordezy Ladder Pass", "Love word<br>ladders?", "Climb as many as you like on BGameWorld.",
          ["cold", "cord", "word", "ward", "warm"], 50, 14, [(420, 236, 22), (52, 250, 15)]),
     "Love Word Ladders? Play Unlimited Word Ladder Puzzles Online",
     "COLD to WARM in four moves: change one letter at a time and every step must be a real word. The Wordezy Ladder Pass unlocks unlimited "
     f"word ladders on BGameWorld in Easy, Medium and Hard. $4.99 once, no subscription. {KEYS}"),
    (paper(),
     "Finished Today's Word Ladder? Play Unlimited Word Ladders",
     "Done with today's daily word ladder and want more? The Wordezy Ladder Pass unlocks unlimited extra word ladders on BGameWorld, "
     f"from easy to hard, with hints when you need them. $4.99 one-time, play on any device. {KEYS}"),
]

# Round 2: New Year 2027, one a day 31 Dec - 5 Jan at 15:00 UTC (s066-s071). Every ladder checked with the game's
# own word lists and routes (getLinkPuzzle): YEAR>NEXT 3, LAST>NEXT 3, HOPE>WISH 5, GOAL>PLAN 7, COLD>HEAT 4, WISH>LUCK 5.
KEYS2 = "Word ladder puzzles, word games for adults, New Year activities, online word game."
PINS2 = [
    (felt("Wordezy Ladder Pass", "New year,<br>new ladders", "Unlimited word ladders for 2027, for $4.99 once.",
          ["year", "near", "neat", "next"], 56, 22, [(410, 250, 24), (60, 262, 16), (380, 300, 14)]),
     "New Year, New Word Ladders: Unlimited Word Ladder Puzzles for 2027",
     "Start 2027 with a new puzzle habit. Change one letter at a time to climb from YEAR to NEXT. The Wordezy Ladder Pass "
     f"unlocks unlimited word ladder puzzles on BGameWorld in Easy, Medium and Hard, with hints when you're stuck. $4.99 once, no subscription. {KEYS2}"),
    (checklist("Your 2027 puzzle habit", badge_top=52, items=["Today's daily ladder, free for everyone", "Unlimited extra ladders with the Pass",
               "Easy, Medium and Hard", "Hints when you're stuck", "Phone, tablet or computer"]),
     "A Word Ladder a Day in 2027: Wordezy Ladder Pass, $4.99 Once",
     "Make word ladders your 2027 puzzle habit. The daily ladder on BGameWorld stays free for everyone, and the Wordezy Ladder Pass "
     f"unlocks unlimited extra ladders in Easy, Medium and Hard. Plays in your browser on phone, tablet or computer. $4.99 one-time. {KEYS2}"),
    (levels("Easy to hard, all year", "From a quick 3-move climb to a 7-move brain-teaser, as many as you like.",
            [("Easy", "last", "next", 3), ("Medium", "hope", "wish", 5), ("Hard", "goal", "plan", 7)]),
     "Word Ladder Puzzles from Easy to Hard: LAST to NEXT, HOPE to WISH, GOAL to PLAN",
     "Three levels of word ladders: a quick climb like LAST to NEXT, a medium one like HOPE to WISH, or a 7-move brain-teaser like "
     f"GOAL to PLAN. The Wordezy Ladder Pass gives you unlimited ladders at every level on BGameWorld. $4.99 once. {KEYS2}"),
    (felt("Wordezy Ladder Pass", "Cozy up with<br>word ladders", "Cold outside? Climb as many as you like.",
          ["cold", "hold", "held", "head", "heat"], 50, 14, [(420, 236, 22), (52, 250, 15)]),
     "Cozy Winter Word Ladders: Climb from COLD to HEAT, Unlimited Puzzles",
     "A cozy winter puzzle: climb from COLD to HEAT, changing one letter at a time, and every step must be a real word. The Wordezy "
     f"Ladder Pass unlocks unlimited word ladders on BGameWorld in Easy, Medium and Hard. $4.99 once, no subscription. {KEYS2}"),
    (paper("Can't wait for tomorrow's ladder?", "Keep climbing: unlimited ladders with the Pass.", ["last", "past", "pest", "nest", "next"]),
     "Can't Wait for Tomorrow's Word Ladder? Play Unlimited Word Ladders",
     "Finished today's daily word ladder and want more? The Wordezy Ladder Pass unlocks unlimited extra word ladders on BGameWorld, "
     f"from easy to hard, with hints when you need them. $4.99 one-time, play on any device. {KEYS2}"),
    (felt("Wordezy Ladder Pass", "Climb into<br>the new year", "Unlimited word ladders, for $4.99 once.",
          ["wish", "dish", "disk", "dusk", "duck", "luck"], 46, 10, [(420, 236, 22), (52, 250, 15)]),
     "Climb into the New Year: WISH to LUCK and Unlimited Word Ladders",
     "From WISH to LUCK in five moves: change one letter at a time and every step is a real word. The Wordezy Ladder Pass unlocks "
     f"unlimited word ladder puzzles on BGameWorld in Easy, Medium and Hard. $4.99 once, no subscription. {KEYS2}"),
]
ROUNDS = {"1": (PINS, 61, dt.datetime(2026, 12, 25, tzinfo=dt.timezone.utc)),
          "2": (PINS2, 66, dt.datetime(2026, 12, 31, tzinfo=dt.timezone.utc))}

def link(pid):
    return f"https://bgameworld.com/pass/?utm_source=pinterest&utm_medium=social&utm_campaign=ladder-pass&utm_content={pid}"

CHECK = """() => { const c = document.querySelector('.p').getBoundingClientRect(), bad = [];
  for (const el of document.querySelectorAll('h1, .sub, .cta, .ladder, ul, .lvl, .board, .badge')) {
    const r = el.getBoundingClientRect();
    if (r.right > c.right + 1 || r.left < c.left - 1 || r.bottom > c.bottom - 6) bad.push(el.className || el.tagName); }
  const t = document.querySelector('.sub') || document.querySelector('h1'), pic = document.querySelector('.ladder, ul, .lvl, .board');
  if (t && pic && t.getBoundingClientRect().bottom > pic.getBoundingClientRect().top - 24) bad.push('text runs into the picture');
  const last = [...document.querySelectorAll('ul, .lvl, .board')].pop(), cta = document.querySelector('.cta');
  if (last && last.getBoundingClientRect().bottom > cta.getBoundingClientRect().top - 8) bad.push('runs into the button');
  const h = document.querySelector('.cream h1'), b = document.querySelector('.badge');
  if (h && b && h.getBoundingClientRect().right > b.getBoundingClientRect().left - 4 && h.getBoundingClientRect().bottom > b.getBoundingClientRect().top) bad.push('title under the badge');
  const ul = document.querySelector('.cream ul');
  if (ul && b && b.getBoundingClientRect().bottom > ul.getBoundingClientRect().top - 4) bad.push('badge over the list');
  return bad; }"""

def main(dry=False, rnd="2"):
    PINS, FIRST_ID, FIRST_DAY = ROUNDS[rnd]
    import pins_index
    OUT.mkdir(parents=True, exist_ok=True); tmp = pathlib.Path(tempfile.mkdtemp()); bad = {}; rows = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 500, "height": 750}, device_scale_factor=2)
        for k, (html, title, desc) in enumerate(PINS):
            pid = f"s{FIRST_ID + k:03d}"; at = (FIRST_DAY + dt.timedelta(days=k, hours=HOUR)).strftime("%Y-%m-%dT%H:%M:%SZ")
            assert len(title) <= 100 and len(desc) <= 500, (pid, len(title), len(desc))
            f = tmp / f"{pid}.html"; f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{html}</body></html>')
            pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
            x = pg.evaluate(CHECK)
            if x: bad[pid] = x
            pg.locator(".p").screenshot(path=str(OUT / f"{pid}.jpg"), type="jpeg", quality=88)
            rows.append(dict(id=pid, at=at, title=title, desc=desc))
        b.close()
    for k, v in bad.items(): print("LAYOUT", k, v)
    if bad: raise SystemExit("fix the layout problems above; nothing written")
    if dry: return print("rendered", [r["id"] for r in rows])
    path = SITE / "src/pins.json"
    ids = {r["id"] for r in rows}
    old = json.loads(path.read_text())
    assert not any(p["id"] in ids and p.get("game") != "pass" for p in old), "those ids are taken"
    pins = [p for p in old if p["id"] not in ids]   # re-running a round replaces only that round
    for r in rows:
        pins.append({"id": r["id"], "at": r["at"], "board": "shop", "game": "pass", "title": r["title"], "description": r["desc"],
                     "link": link(r["id"]), "image": f"https://bgameworld.com/social/shoppin/{r['id']}.jpg",
                     "bytes": (OUT / f"{r['id']}.jpg").stat().st_size})
    pins.sort(key=lambda p: p["at"])
    path.write_text(json.dumps(pins, indent=1, ensure_ascii=False))
    pins_index.build()
    print(f"{len(rows)} Wordezy Ladder Pass Pins, {rows[0]['at']} -> {rows[-1]['at']}")

if __name__ == "__main__":
    # python3 pass_pins.py [round] [--dry]   (round 1: 25-29 Dec, round 2: New Year, 31 Dec - 5 Jan)
    main(dry="--dry" in sys.argv, rnd=next((a for a in sys.argv[1:] if a in ROUNDS), "2"))
