"""The Mr. Bean fan page: a Facebook Page about Mr. Bean that also shows BGameWorld's puzzles.

Every day (UTC): a Mr. Bean-themed puzzle at 10:00 and 20:00, and a picture poll at 15:00. 7-20 Dec 2026.
No Mr. Bean pictures or clips anywhere: the puzzles use BGameWorld's own design (Mr. Bean only in the
words), the polls are text cards. The Worker posts them (src/fanpage.js), with each puzzle's link in
the Page's first comment, never in the post.

    python3 fanpage.py      # check every puzzle, render images to social/fan/, write src/fanposts.json

Word ladders open that exact ladder in Wordezy Ladder; word searches and scrambles open today's game.
"""
import json, pathlib, tempfile, datetime as dt
import gamedata as g
import design as d
from nov import ladder, scramble, search

SITE = d.SITE
PAGE = "mrbean"
START = dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc)
TAGS = {"puzzle": "#MrBean #RowanAtkinson #wordpuzzle #brainteaser #funny",
        "poll": "#MrBean #RowanAtkinson #comedy #funny #classic"}
FILLERS = ["MINI", "TEDDY", "TWEED", "BEAN", "SUIT", "TIE", "GOLF", "BEACH", "POOL", "EXAM", "HOTEL", "PARK", "CAKE", "TOAST"]

# ------------------------------------------------------------------ puzzles: a ladder in the morning, a search or scramble at night
LADDERS = [
    ("bean", "mini", "Get BEAN back to his MINI before someone takes his parking spot."),
    ("mini", "lock", "He never leaves the Mini without its padlock. How fast can you get there?"),
    ("bean", "hair", "Haircut time. Would you trust him with the scissors?"),
    ("bean", "swim", "Off to the pool. Mind the high diving board."),
    ("mini", "cake", "Party time. Who's getting a slice: Teddy or Irma?"),
    ("bean", "golf", "A round of crazy golf, Bean style. What's your route?"),
    ("bean", "sand", "A day at the beach. What could possibly go wrong?"),
    ("bean", "park", "Lunch in the park. Anyone for a sandwich?"),
    ("bean", "gift", "Christmas is coming. What's in the box?"),
    ("mini", "park", "Parking the Mini, the Bean way. Can you do it in 5?"),
    ("bean", "film", "Off to the cinema. Popcorn ready?"),
    ("bean", "road", "Holiday road trip. Are we there yet?"),
    ("mini", "dive", "From the Mini to the diving board in 3 moves. Easy, or is it?"),
    ("bean", "coat", "That tweed jacket is a classic. Quick one: 3 moves."),
]
SEARCHES = [  # (word, line before the puzzle)
    ("ARMCHAIR", "The comfiest seat in the house, even strapped to the roof of a Mini."),
    ("SANDWICH", "The most famous sandwich ever made on a park bench."),
    ("FIREWORKS", "The quickest way to paint a room. Don't try it at home."),
    ("TURKEY", "Not a good hat for Christmas dinner."),
    ("SWIMMING", "Swimming trunks on, the high board is waiting."),
    ("HOLIDAY", "A train ticket, a camera and a lot of luck."),
    ("DENTIST", "Open wide. This might hurt a little."),
]
SCRAMBLES = [  # (word, seed, hint shown on the picture)
    ("teddy", 41, "Mr. Bean's best friend."),
    ("haircut", 42, "Just a little off the top?"),
    ("padlock", 43, "Keeps the Mini safe."),
    ("camera", 44, "He films everything on holiday."),
    ("waiter", 45, "Is everything all right with your meal, sir?"),
    ("golfer", 46, "Crazy golf, all over town."),
    ("exam", 47, "Pencils down! Eyes on your own paper."),
]

def search_themed(word, seed, line):
    """A straight line for the word, three decoys made of its own pieces, themed fillers."""
    n = len(word); rnd = __import__("random").Random(seed)
    dirs = [(0, 1), (1, 0), (1, 1), (0, -1), (-1, 0), (-1, -1), (1, -1), (-1, 1)]
    for _ in range(500):
        dr, dc = rnd.choice(dirs)
        r0, c0 = rnd.randrange(g.NWS), rnd.randrange(g.NWS)
        cells = [(r0 + dr * i, c0 + dc * i) for i in range(n)]
        if all(0 <= r < g.NWS and 0 <= c < g.NWS for r, c in cells): break
    others = [w for w in FILLERS if word not in w and w not in word][:8]
    decoys = [(word[:n - 2], rnd.choice(dirs)), (word[:n - 3], rnd.choice(dirs)), (word[2:], rnd.choice(dirs))]
    note = f"The {word[:n - 2]} and {word[2:]} near-misses are decoys."
    p = search(word, cells, others, decoys, seed, note)
    p["caption"] = f"{line} {p['caption']}"
    return p

def build():
    P, k = [], 0
    for day in range(14):
        a, b, q = LADDERS[day]
        p1 = ladder(a, b, q)
        if day % 2 == 0:
            w, line = SEARCHES[day // 2]; p2 = search_themed(w, 300 + day, line)
        else:
            w, seed, hint = SCRAMBLES[day // 2]; p2 = scramble(w, seed, hint)
        for p, hour in ((p1, 10), (p2, 20)):
            k += 1
            p["id"] = f"mb{k:02d}"; p["kind"] = "puzzle"
            p["at"] = (START + dt.timedelta(days=day, hours=hour)).strftime("%Y-%m-%dT%H:%M:%SZ")
            P.append(p)
    return P

def play_link(p):
    extra = p["link_params"] + "&" if p.get("link_params") else ""
    return f"{d.game(p['game'])['url']}/?{extra}utm_source=facebook&utm_medium=fanpage&utm_campaign={PAGE}&utm_content={p['id']}"

# ------------------------------------------------------------------ polls: text cards, well-known moments only
POLLS = [
    ("Which one gets you every time?", "The turkey stuck on his head", "Driving the Mini from an armchair on the roof"),
    ("Who's his real best friend?", "Teddy", "Irma Gobb"),
    ("Funniest mess?", "Painting the flat with fireworks", "Making a sandwich in the park"),
    ("Which would you watch again right now?", "The high diving board at the pool", "Getting changed on the beach"),
    ("Which went worse?", "His trip to the dentist", "Him cutting other people's hair"),
    ("Best film?", "Bean (1997)", "Mr. Bean's Holiday (2007)"),
    ("Greatest rival?", "The little blue three-wheeler", "The man next to him in the exam"),
    ("Mr. Bean is...", "Secretly a genius", "A walking disaster"),
    ("Worst dinner?", "Steak tartare at the restaurant", "Seafood on holiday in France"),
    ("Would you let him...", "Cut your hair", "Look after your baby"),
    ("Which day out?", "Crazy golf all over town", "Wash day at the launderette"),
    ("Best Christmas moment?", "The turkey", "Playing with the nativity scene in the shop"),
    ("His best skill?", "Getting out of trouble", "Getting into trouble"),
    ("Funniest in the car?", "Getting dressed while driving", "Padlocking the Mini's door"),
]
POLL_CSS = """
*{box-sizing:border-box}html,body{margin:0;background:#fff}
.post{width:540px;height:675px;background:#FBF8F1;color:#121212;font-family:"Libre Franklin",sans-serif;display:flex;flex-direction:column;padding:30px 30px 26px}
.top{display:flex;justify-content:space-between;align-items:center;font:700 15px/1 "Libre Franklin",sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#6B6B6B}
.top b{background:#121212;color:#fff;padding:7px 12px;border-radius:999px;letter-spacing:.06em}
h1{margin:26px 0 0;font:700 50px/1.02 "Zilla Slab",serif;letter-spacing:-.02em}
.opts{flex:1;display:flex;flex-direction:column;justify-content:center;gap:18px}
.o{display:flex;align-items:center;gap:18px;background:#fff;border:3px solid #121212;border-radius:18px;padding:20px 22px;box-shadow:6px 6px 0 #121212}
.o i{flex:none;width:58px;height:58px;border-radius:50%;display:grid;place-items:center;font:700 32px/1 "Zilla Slab",serif;font-style:normal;color:#121212}
.o span{font:650 26px/1.2 "Libre Franklin",sans-serif}
.a i{background:#A8D45B}.b i{background:#F5C54A}
.or{align-self:center;font:700 20px/1 "Zilla Slab",serif;color:#6B6B6B;margin:-6px 0}
.foot{font:500 17px/1.3 "Libre Franklin",sans-serif;color:#4A4A4A;text-align:center}
"""
def poll_html(q, a, b):
    e = d.e
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{d.FONT}{POLL_CSS}</style></head><body>
<div class="post"><div class="top"><span>Mr. Bean fans</span><b>Poll</b></div><h1>{e(q)}</h1>
<div class="opts"><div class="o a"><i>A</i><span>{e(a)}</span></div><div class="or">or</div><div class="o b"><i>B</i><span>{e(b)}</span></div></div>
<div class="foot">A fan page. Not affiliated with Mr. Bean or Rowan Atkinson.</div></div></body></html>"""

def render_polls(polls, out):
    from playwright.sync_api import sync_playwright
    tmp = pathlib.Path(tempfile.mkdtemp()); bad = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": 675}, device_scale_factor=2)
        for p in polls:
            f = tmp / f"{p['id']}.html"; f.write_text(poll_html(p["q"], p["a"], p["b"]))
            pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(100)
            over = pg.evaluate("""() => { const c = document.querySelector('.post').getBoundingClientRect();
              return [...document.querySelectorAll('h1,.o,.foot')].some(el => { const r = el.getBoundingClientRect(); return r.bottom > c.bottom - 8 || r.right > c.right - 8; }) }""")
            if over: bad.append(p["id"])
            pg.locator(".post").screenshot(path=str(out / f"{p['id']}.png"))
        b.close()
    return bad

def main():
    import render
    out = SITE / "social" / "fan"; out.mkdir(parents=True, exist_ok=True)
    P = build()
    rep = render.render(P, "fb", out)
    bad = {k: v for k, v in rep.items() if v["bad"] or not v["fonts"]}
    polls = [dict(id=f"mbp{i + 1:02d}", q=q, a=a, b=b, at=(START + dt.timedelta(days=i, hours=15)).strftime("%Y-%m-%dT%H:%M:%SZ"))
             for i, (q, a, b) in enumerate(POLLS)]
    bad_polls = render_polls(polls, out)
    if bad or bad_polls: raise SystemExit(f"layout problems: {bad} {bad_polls}")
    rows = [{"id": p["id"], "page": PAGE, "kind": "puzzle", "game": p["game"], "at": p["at"], "image": f"social/fan/{p['id']}.png",
             "caption": p["caption"].format(link=play_link(p)) + "\n\n" + TAGS["puzzle"]} for p in P]
    rows += [{"id": p["id"], "page": PAGE, "kind": "poll", "at": p["at"], "image": f"social/fan/{p['id']}.png",
              "caption": f"{p['q']} 😂\n\nA: {p['a']}\nB: {p['b']}\n\n{TAGS['poll']}"} for p in polls]
    rows.sort(key=lambda r: r["at"])
    (SITE / "src" / "fanposts.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(f"{len(P)} puzzles + {len(polls)} polls -> social/fan/, src/fanposts.json ({len(rows)} posts, {rows[0]['at']} to {rows[-1]['at']})")

if __name__ == "__main__":
    main()
