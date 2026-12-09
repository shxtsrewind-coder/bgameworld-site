"""Free printable puzzle sheets for the second Pinterest account, served at printables.bgameworld.com.

Each printable is a 2-page US Letter PDF (puzzle, then answer key) with its own page on the site, which offers
the PDF and a "Play online, no printing" button into the matching BGameWorld game. Two Pin designs per sheet
go out through the RSS feeds at printables.bgameworld.com/feed/<board>.xml (src/printpins.json).

    python3 printables.py         # builds everything under printables/ and writes src/printpins.json

Pinterest only auto-publishes feeds from a site the account has claimed, and printables.bgameworld.com couldn't
be claimed (the first account has bgameworld.com), so the Pins go up by CSV bulk upload instead, which needs no
claim: bulk_csv() re-dates src/printpins.json and writes the CSV for Settings > Import content.
"""
import json, random, re, shutil, tempfile, pathlib, datetime as dt
from playwright.sync_api import sync_playwright
import gamedata as g, design as d

SITE = d.SITE
OUT = SITE / "printables"
HOST = "https://printables.bgameworld.com"
VERIFY = "0da95dcc42caca0b4dddf7fb7e6e82b3"                 # Pinterest claim code for printables.bgameworld.com (p:domain_verify)
START = dt.date(2026, 11, 29)                # first Pins (one is in the feed straight away, so Pinterest accepts it)
E = d.e

BOARDS = {
    "word-searches": ("Printable Word Searches", "Free printable word search puzzles with answer keys: Christmas, winter, holidays and more. Print at home or play online at BGameWorld."),
    "word-puzzles": ("Printable Word Puzzles", "Free printable word scrambles and word ladders with answer keys, for adults, families and classrooms."),
    "kids": ("Printable Puzzles for Kids", "Free printable word searches and word scrambles for kids, with big letters and answer keys. Great for classrooms and rainy days."),
}

# ------------------------------------------------------------------ the sheets
# kind: search (level adult 15x15 all directions / large 12x12 big letters / kids 10x10 across + down), scramble, ladder
P = [
 dict(slug="christmas-word-search", kind="search", level="adult", title="Christmas Word Search", theme="Christmas", color="#C8102E", board="word-searches",
      words="ANGEL BELLS CANDLE CAROL CHIMNEY COOKIES ELVES GIFTS HOLLY MISTLETOE ORNAMENT REINDEER RIBBON SANTA SLEIGH STOCKING TINSEL WREATH"),
 dict(slug="winter-word-search-for-kids", kind="search", level="kids", title="Winter Word Search for Kids", theme="winter", color="#2F6FD1", board="kids",
      words="SNOW SLED SCARF BOOTS MITTENS COCOA ICICLE FROST IGLOO COAT"),
 dict(slug="large-print-christmas-word-search", kind="search", level="large", title="Large Print Christmas Word Search", theme="Christmas", color="#1E7B4F", board="word-searches",
      words="STAR TREE GIFT BELL SNOW SANTA CAROL CANDY WREATH LIGHTS ANGEL TOYS"),
 dict(slug="christmas-word-scramble", kind="scramble", level="adult", title="Christmas Word Scramble", theme="Christmas", color="#C8102E", board="word-puzzles",
      words="REINDEER SNOWMAN CHIMNEY STOCKING SLEIGH COOKIES ORNAMENT MISTLETOE HOLLY GINGERBREAD JINGLE ELVES"),
 dict(slug="winter-word-ladders", kind="ladder", level="adult", title="Winter Word Ladders", theme="winter", color="#2F6FD1", board="word-puzzles",
      words="COLD-HEAT WOOL-COAT COLD-WARM NOSE-TOES MILK-CAKE EAST-WEST"),
 dict(slug="christmas-cookies-word-search", kind="search", level="adult", title="Christmas Cookies Word Search", theme="Christmas baking", color="#9A5B2E", board="word-searches",
      words="GINGERBREAD SUGAR BUTTER FLOUR SPRINKLES ICING CINNAMON NUTMEG VANILLA OVEN DOUGH CUTTER FROSTING SHORTBREAD PEPPERMINT CHOCOLATE"),
 dict(slug="snow-day-word-search-for-kids", kind="search", level="kids", title="Snow Day Word Search for Kids", theme="snow day", color="#1C8BA0", board="kids",
      words="SLED SNOWBALL SHOVEL CARROT MITTEN PLAY HILL FORT FLAKE BOOTS"),
 dict(slug="winter-word-scramble-for-kids", kind="scramble", level="kids", title="Winter Word Scramble for Kids", theme="winter", color="#2F6FD1", board="kids",
      words="SNOWMAN SCARF CHILLY BLANKET PENGUIN COCOA SNOWBALL JINGLE SLEIGH COOKIES"),
 dict(slug="arctic-animals-word-search", kind="search", level="adult", title="Arctic Animals Word Search", theme="Arctic animals", find="Arctic animals", color="#1C8BA0", board="word-searches",
      words="POLAR_BEAR WALRUS SEAL ARCTIC_FOX SNOWY_OWL CARIBOU NARWHAL BELUGA LEMMING ORCA PUFFIN MUSK_OX HARE WOLF ERMINE WOLVERINE"),
 dict(slug="new-years-eve-word-search", kind="search", level="adult", title="New Year's Eve Word Search", theme="New Year's Eve", color="#1F2A5A", board="word-searches",
      words="MIDNIGHT COUNTDOWN FIREWORKS CONFETTI PARTY CHEERS TOAST RESOLUTION CALENDAR BALLOONS SPARKLER CELEBRATE FRIENDS JANUARY HAPPY DANCE"),
 dict(slug="nutcracker-word-search", kind="search", level="large", title="Large Print Nutcracker Word Search", theme="The Nutcracker ballet", find="words from The Nutcracker", color="#6B3FA0", board="word-searches",
      words="BALLET CLARA PRINCE MOUSE_KING SUGAR_PLUM FAIRY WALTZ SOLDIER DANCER MUSIC CANDY TREE"),
 dict(slug="holiday-word-ladders", kind="ladder", level="adult", title="Holiday Word Ladders", theme="the holidays", color="#C8102E", board="word-puzzles",
      words="WISH-GIFT BELL-RING CARD-WISH TOYS-GIFT CAKE-PIES YEAR-WEEK"),
 dict(slug="christmas-word-search-for-kids", kind="search", level="kids", title="Christmas Word Search for Kids", theme="Christmas", color="#1E7B4F", board="kids",
      words="SANTA ELF TREE STAR GIFT BELL TOYS SNOW CANDY SLEIGH"),
 dict(slug="winter-sports-word-search", kind="search", level="adult", title="Winter Sports Word Search", theme="winter sports", color="#24508F", board="word-searches",
      words="SKIING SKATING HOCKEY SLEDDING CURLING SNOWBOARD BOBSLED BIATHLON LUGE SLALOM PUCK RINK GOGGLES HELMET SLOPE SKELETON"),
]
GAME = {"search": "search", "scramble": "scramble", "ladder": "ladder"}

# ------------------------------------------------------------------ word search
DIR8 = [(0, 1), (1, 0), (1, 1), (-1, 1), (0, -1), (-1, 0), (-1, -1), (1, -1)]
LEVEL = {  # grid size, directions words may run, letter size on the sheet
    "adult": (15, DIR8, "across, down, diagonally and backwards"),
    "large": (12, [(0, 1), (1, 0), (1, 1)], "across, down and diagonally"),
    "kids": (10, [(0, 1), (1, 0)], "across and down"),
}
FILL = "AAABCDEEEEFGHIIILLMNNNOOOPRRRSSSTTTUUWY"

def count(grid, w):
    n = len(grid); k = 0
    for r in range(n):
        for c in range(n):
            for dr, dc in DIR8:
                if all(0 <= r + dr * i < n and 0 <= c + dc * i < n and grid[r + dr * i][c + dc * i] == ch for i, ch in enumerate(w)): k += 1
    return k

def make_search(words, level, seed):
    n, dirs, _ = LEVEL[level]
    assert all(len(w) <= n for w in words) and len(set(words)) == len(words)
    assert not any(a != b and (a in b or a[::-1] in b) for a in words for b in words), "a word hides inside another"
    rnd = random.Random(seed)
    for _ in range(4000):
        grid = [[None] * n for _ in range(n)]; place = {}
        for w in sorted(words, key=len, reverse=True):
            opts = []
            for dr, dc in dirs:
                for r in range(n):
                    for c in range(n):
                        cells = [(r + dr * i, c + dc * i) for i in range(len(w))]
                        if all(0 <= a < n and 0 <= b < n and grid[a][b] in (None, w[i]) for i, (a, b) in enumerate(cells)):
                            opts.append(cells)
            if not opts: break
            cells = rnd.choice(opts)
            for i, (a, b) in enumerate(cells): grid[a][b] = w[i]
            place[w] = cells
        else:
            for a in range(n):
                for b in range(n):
                    if grid[a][b] is None: grid[a][b] = rnd.choice(FILL)
            # no rude word anywhere, except inside a listed word (GINGERBREAD read backwards has NIG in it)
            if all(count(grid, w) == 1 for w in words) and all(count(grid, b) == sum(w.count(b) + w[::-1].count(b) for w in words) for b in g.WS_BAD):
                return grid, place
    raise RuntimeError(f"no grid for {words}")

# ------------------------------------------------------------------ scramble and ladders
_DICT = set(g.FREQ) | g.LET_VALID | {w for L in g.SCR_ANS.values() for w in L}
def anagrams(w):
    s = sorted(w.lower()); return [x for x in _DICT if len(x) == len(w) and sorted(x) == s and x != w.lower()]

def make_scramble(words, seed):
    out = []
    for i, w in enumerate(words):
        assert not anagrams(w), (w, anagrams(w))          # exactly one answer
        out.append((g.derange(w, seed + i), w))
    return out

def make_ladders(pairs):
    out = []
    for p in pairs:
        a, b = p.lower().split("-")
        path = g.ladder_path(a, b); g.ladder_ok(path)
        assert 3 <= len(path) - 1 <= 6, (p, path)
        out.append(path)
    return out

# ------------------------------------------------------------------ sheet HTML (US Letter, also prints on A4 with "fit to page")
SHEET_CSS = f"""{d.FONT}
@page{{size:8.5in 11in;margin:0}}*{{box-sizing:border-box}}html,body{{margin:0;background:#fff}}
.sheet{{width:8.5in;height:11in;padding:.55in .6in .5in;position:relative;overflow:hidden;color:#121212;font-family:"Libre Franklin",sans-serif;page-break-after:always}}
.head{{display:flex;justify-content:space-between;align-items:center;font:500 13px/1 "Libre Franklin";color:#4A4A4A}}
.head img{{width:110px}}.head .nd span{{display:inline-block;margin-left:18px}}.head .nd i{{display:inline-block;width:130px;border-bottom:1.3px solid #121212;margin-left:6px}}
h1{{font:700 44px/1.02 "Zilla Slab",serif;letter-spacing:-.01em;margin:22px 0 6px}}
.bar{{height:5px;width:90px;background:var(--c);border-radius:3px;margin:0 0 12px}}
.how{{font:500 15px/1.4 "Libre Franklin";color:#4A4A4A;margin:0 0 18px}}
.grid{{border-collapse:collapse;margin:0 auto;position:relative}}
.grid td{{border:1px solid #c9c9c4;text-align:center;font-weight:600;padding:0}}
.gwrap{{position:relative;width:max-content;margin:0 auto}}.gwrap svg{{position:absolute;left:0;top:0}}
.bank{{margin:20px 0 0;border:1.5px solid #121212;border-radius:10px;padding:12px 16px}}
.bank b{{display:block;font:700 15px/1 "Zilla Slab";letter-spacing:.06em;text-transform:uppercase;margin-bottom:8px;color:var(--c)}}
.bank ul{{list-style:none;margin:0;padding:0;columns:var(--cols,3);column-gap:20px}}
.bank li{{font:600 var(--bs,15px)/1.6 "Libre Franklin";break-inside:avoid}}.bank li:before{{content:"";display:inline-block;width:.8em;height:.8em;border:1.4px solid #121212;border-radius:2px;margin-right:8px;vertical-align:-1px}}
.foot{{position:absolute;left:.6in;right:.6in;bottom:.42in;display:flex;justify-content:space-between;align-items:flex-end;border-top:1px solid #DCDCD7;padding-top:8px;font:500 12px/1.35 "Libre Franklin";color:#4A4A4A}}
.foot b{{color:#121212}}
.rows{{margin:6px 0 0}}.row{{display:flex;align-items:center;gap:16px;padding:9px 0;border-bottom:1px solid #DCDCD7}}
.row .n{{width:26px;font:700 18px/1 "Zilla Slab";color:var(--c)}}
.tiles{{display:flex;gap:4px;width:4.1in}}.tiles span{{width:28px;height:32px;border:1.5px solid #121212;border-radius:5px;display:grid;place-items:center;font:700 19px/1 "Zilla Slab"}}
.line{{flex:1;border-bottom:1.4px solid #121212;height:26px;font:600 18px/26px "Libre Franklin";letter-spacing:.12em;color:#4A4A4A}}
.ladders{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px 26px;margin-top:8px}}
.lad{{display:flex;flex-direction:column;align-items:center;gap:5px}}.lad .k{{font:600 12px/1 "Libre Franklin";color:#6B6B6B;text-transform:uppercase;letter-spacing:.06em}}
.lw{{display:flex;gap:4px}}.lw span{{width:30px;height:32px;border:1.5px solid #121212;border-radius:5px;display:grid;place-items:center;font:700 19px/1 "Zilla Slab"}}
.lw.end span{{background:var(--c);color:#fff;border-color:var(--c)}}.lw.blank span{{border-style:dashed;border-color:#8a8a8a}}
.note{{font:500 13px/1.4 "Libre Franklin";color:#6B6B6B;margin-top:14px}}
.ans .grid td{{color:#555}}
"""

def foot(p, page):
    g_ = d.game(GAME[p["kind"]])
    right = "Answer key on page 2" if page == 1 else "Answers"
    return (f'<div class="foot"><div>Free printable from <b>BGameWorld</b> &middot; More free puzzles every day at <b>bgameworld.com</b><br>'
            f'Prefer your phone? Play {E(g_["name"])} online free: <b>{E(g_["url"].replace("https://", ""))}</b></div><div>{right}</div></div>')

def head(): return f'<div class="head"><img src="file://{SITE}/logo.webp" alt=""><div class="nd"><span>Name<i></i></span><span>Date<i></i></span></div></div>'

LABELS = {}                                    # grid word -> how it's written in the word list (POLARBEAR -> POLAR BEAR)
def label(w): return LABELS.get(w, w)

def search_html(p, grid, place, answers=False):
    n, _, how = LEVEL[p["level"]]
    cell = {"adult": 31, "large": 40, "kids": 44}[p["level"]]; fs = {"adult": 18, "large": 27, "kids": 28}[p["level"]]
    rows = "".join("<tr>" + "".join(f'<td style="width:{cell}px;height:{cell}px;font-size:{fs}px">{ch}</td>' for ch in r) + "</tr>" for r in grid)
    svg = ""
    if answers:
        lines = []
        for w, cells in place.items():
            (r0, c0), (r1, c1) = cells[0], cells[-1]
            x0, y0, x1, y1 = (c0 + .5) * cell, (r0 + .5) * cell, (c1 + .5) * cell, (r1 + .5) * cell
            lines.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="var(--c)" stroke-opacity=".32" stroke-width="{cell * .72}" stroke-linecap="round"/>')
        svg = f'<svg width="{n * cell}" height="{n * cell}">{"".join(lines)}</svg>'
    words = sorted(place, key=label)
    cols = 3
    bank = f'<div class="bank" style="--cols:{cols};--bs:{ {"adult": "15px", "large": "18px", "kids": "19px"}[p["level"]] }"><b>Find these {len(words)} words</b><ul>{"".join(f"<li>{E(label(w))}</li>" for w in words)}</ul></div>'
    title = ("Answer key: " if answers else "") + p["title"]
    find = p.get("find", f'{p["theme"]} words')
    how_txt = "" if answers else f'<p class="how">Find all {len(words)} {E(find)} hidden in the grid. Words go {how}.</p>'
    return (f'<div class="sheet{" ans" if answers else ""}" style="--c:{p["color"]}">{head() if not answers else ""}<h1>{E(title)}</h1><div class="bar"></div>{how_txt}'
            f'<div class="gwrap"><table class="grid">{rows}</table>{svg}</div>{"" if answers else bank}{foot(p, 2 if answers else 1)}</div>')

def scramble_html(p, items, answers=False):
    kids = p["level"] == "kids"
    rows = ""
    for i, (s, w) in enumerate(items, 1):
        tiles = "".join(f"<span>{ch}</span>" for ch in s)
        line = (E(w) if answers else (E(w[0]) + " _" * (len(w) - 1) if kids else ""))
        rows += f'<div class="row"><span class="n">{i}</span><span class="tiles">{tiles}</span><span class="line">{line}</span></div>'
    how = (f'Unscramble each word. Every answer is about {E(p["theme"])}.' + (" The first letter is there to help you." if kids else ""))
    title = ("Answer key: " if answers else "") + p["title"]
    return (f'<div class="sheet{" ans" if answers else ""}" style="--c:{p["color"]}">{"" if answers else head()}<h1>{E(title)}</h1><div class="bar"></div>'
            f'{"" if answers else f"<p class=how>{how}</p>"}<div class="rows">{rows}</div>{foot(p, 2 if answers else 1)}</div>')

def ladder_html(p, paths, answers=False):
    def word(w, cls=""): return f'<div class="lw {cls}">{"".join(f"<span>{ch}</span>" for ch in w)}</div>'
    blocks = ""
    for i, path in enumerate(paths, 1):
        mid = "".join(word(w) if answers else word("    ", "blank") for w in path[1:-1])
        blocks += (f'<div class="lad"><span class="k">Ladder {i} &middot; {len(path) - 1} moves</span>{word(path[0], "end")}{mid}{word(path[-1], "end")}</div>')
    how = "Change one letter at a time to turn the top word into the bottom word. Every step must be a real word, and each dashed row is one step."
    title = ("Answer key: " if answers else "") + p["title"]
    note = '<p class="note">These are the shortest routes. If you found another with the same number of steps, it counts too.</p>' if answers else ""
    return (f'<div class="sheet{" ans" if answers else ""}" style="--c:{p["color"]}">{"" if answers else head()}<h1>{E(title)}</h1><div class="bar"></div>'
            f'{"" if answers else f"<p class=how>{how}</p>"}<div class="ladders">{blocks}</div>{note}{foot(p, 2 if answers else 1)}</div>')

def build(p, seed):
    if p["kind"] == "search":
        words = [w.replace("_", "") for w in p["words"].split()]
        LABELS.update({w.replace("_", ""): w.replace("_", " ") for w in p["words"].split()})
        grid, place = make_search(words, p["level"], seed)
        p["count"] = len(words)
        return search_html(p, grid, place), search_html(p, grid, place, True)
    if p["kind"] == "scramble":
        items = make_scramble(p["words"].split(), seed); p["count"] = len(items)
        return scramble_html(p, items), scramble_html(p, items, True)
    paths = make_ladders(p["words"].split()); p["count"] = len(paths)
    return ladder_html(p, paths), ladder_html(p, paths, True)

# ------------------------------------------------------------------ Pin images (1000x1500)
PIN_CSS = f"""{d.FONT}*{{box-sizing:border-box}}html,body{{margin:0}}
.pin{{width:500px;height:750px;position:relative;overflow:hidden;font-family:"Libre Franklin",sans-serif}}
.a{{background:var(--c);color:#fff;text-align:center;padding:34px 30px 0}}
.a .lab{{display:inline-block;background:#fff;color:var(--c);font:800 14px/1 "Libre Franklin";letter-spacing:.14em;text-transform:uppercase;padding:9px 14px;border-radius:999px}}
.a h1{{font:700 46px/1.02 "Zilla Slab",serif;letter-spacing:-.01em;margin:16px 0 8px}}
.a .sub{{font:600 17px/1.3 "Libre Franklin";opacity:.95}}
.a img{{width:330px;margin-top:22px;border-radius:4px;box-shadow:0 18px 40px rgba(0,0,0,.35);transform:rotate(-2.5deg)}}
.a .url{{position:absolute;left:0;right:0;bottom:0;background:rgba(0,0,0,.22);font:700 16px/1 "Libre Franklin";padding:14px 0;letter-spacing:.02em}}
.b{{background:#F4F4F1;color:#121212}}
.b .top{{background:var(--c);color:#fff;padding:24px 26px 20px}}
.b .top small{{display:block;font:800 13px/1 "Libre Franklin";letter-spacing:.14em;text-transform:uppercase;opacity:.9}}
.b .top b{{display:block;font:700 38px/1.04 "Zilla Slab",serif;margin-top:8px}}
.b .crop{{margin:22px auto 0;width:440px;height:470px;overflow:hidden;border-radius:10px;background:#fff;box-shadow:0 6px 20px rgba(0,0,0,.12);display:grid;place-items:center}}
.b .crop img{{width:440px}}
.b .bot{{position:absolute;left:0;right:0;bottom:22px;text-align:center}}
.b .bot span{{display:inline-block;background:#121212;color:#fff;font:600 17px/1 "Libre Franklin";padding:14px 22px;border-radius:999px}}
.b .bot small{{display:block;margin-top:10px;font:600 14px/1 "Libre Franklin";color:#4A4A4A}}
"""
TAG = {"kids": "For kids", "large": "Large print", "adult": "Free printable"}

def what(p):
    return {"search": f'{p["count"]} words', "scramble": f'{p["count"]} words', "ladder": f'{p["count"]} ladders'}[p["kind"]]

def pin_a(p):
    sub = f'{what(p)} &middot; answer key included &middot; free PDF'
    return (f'<div class="pin a" style="--c:{p["color"]}"><span class="lab">{TAG[p["level"]]}</span><h1>{E(p["title"])}</h1>'
            f'<div class="sub">{sub}</div><img src="file://{OUT / p["slug"] / "preview.jpg"}"><div class="url">printables.bgameworld.com</div></div>')

def pin_b(p, crop):
    q = {"search": f'Can you find all {p["count"]} words?', "scramble": f'Can you unscramble all {p["count"]}?',
         "ladder": f'Can you climb all {p["count"]} ladders?'}[p["kind"]]
    return (f'<div class="pin b" style="--c:{p["color"]}"><div class="top"><small>{E(p["title"])}</small><b>{q}</b></div>'
            f'<div class="crop"><img src="file://{crop}"></div><div class="bot"><span>Free printable + answer key</span><small>Print it, or play online free</small></div></div>')

# ------------------------------------------------------------------ site pages
PAGE_CSS = """
:root{--ink:#121212;--ink-2:#4A4A4A;--ink-3:#6B6B6B;--paper:#FFFFFF;--paper-2:#F4F4F1;--rule:#DCDCD7;--focus:#2860D8;
  --slab:"Zilla Slab",Rockwell,"Roboto Slab",Georgia,serif;--sans:"Libre Franklin","Franklin Gothic Medium","Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:400 17px/1.65 var(--sans);-webkit-font-smoothing:antialiased}
:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
main{max-width:900px;margin:0 auto;padding:28px 20px 72px}
.top{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px 16px;margin-bottom:30px;padding-bottom:16px;border-bottom:1px solid var(--rule)}
.top img{width:120px;height:auto;display:block}.top nav{display:flex;flex-wrap:wrap;gap:4px 18px}
.top nav a{color:var(--ink);font-size:15px;font-weight:600;text-decoration:none}.top nav a:hover{text-decoration:underline;text-underline-offset:4px}
.crumb{font-size:14px;color:var(--ink-3);margin:0 0 10px}.crumb a{color:var(--ink-3)}
h1{font:700 clamp(34px,7vw,52px)/1.04 var(--slab);letter-spacing:-.02em;margin:0 0 12px}
h2{font:700 24px/1.2 var(--slab);margin:36px 0 10px}
.lede{font-size:19px;line-height:1.55;color:var(--ink-2);margin:0 0 20px}
p,li{color:var(--ink-2)}ul{padding-left:22px}strong{color:var(--ink);font-weight:600}a{color:var(--ink);text-underline-offset:3px}
.one{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px;align-items:start}
.sheetimg{display:block;border:1px solid var(--rule);border-radius:6px;box-shadow:0 10px 30px rgba(0,0,0,.08);width:100%;height:auto}
.btn{display:flex;align-items:center;justify-content:center;text-align:center;gap:8px;min-height:52px;padding:0 22px;border-radius:999px;background:var(--ink);color:#fff;font:600 17px/1 var(--sans);text-decoration:none;margin:0 0 10px}
.btn:hover{background:#333}.btn.ghost{background:transparent;color:var(--ink);border:1.5px solid var(--ink)}.btn.ghost:hover{background:var(--paper-2)}
.meta{font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--c,var(--ink-3));margin:0 0 6px}
.box{border:1px solid var(--rule);border-radius:12px;padding:16px 18px;background:var(--paper-2);margin:14px 0}
.words{columns:3;column-gap:18px;list-style:none;padding:0;margin:0}.words li{font-weight:600;color:var(--ink);font-size:15px}
.cards{list-style:none;padding:0;margin:14px 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px}
.cards a{display:block;text-decoration:none;color:var(--ink);border:1px solid var(--rule);border-radius:12px;overflow:hidden;transition:border-color .2s,transform .2s;height:100%}
.cards a:hover{border-color:var(--ink);transform:translateY(-2px)}
.cards img{display:block;width:100%;height:auto;aspect-ratio:850/1100;object-fit:cover;border-bottom:1px solid var(--rule)}
.cards span{display:block;padding:10px 12px 12px}.cards b{display:block;font:700 17px/1.2 var(--slab)}.cards small{color:var(--ink-3);font-size:13px}
footer{border-top:1px solid var(--rule);margin-top:56px;padding-top:20px;color:var(--ink-3);font-size:15px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 20px}
footer a{color:var(--ink-3)}
@media (max-width:640px){.one{grid-template-columns:1fr}.one>a{order:2}.words{columns:2}}
@media (prefers-reduced-motion:reduce){.cards a{transition:none}.cards a:hover{transform:none}}
"""
ADS = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3551074498139485" crossorigin="anonymous"></script>'

def page_shell(title, desc, canonical, og, body, extra_head=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:site_name" content="BGameWorld Printables">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{og}">
<link rel="icon" href="/favicon.ico"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/fonts/zilla-slab-700.woff2" as="font" type="font/woff2" crossorigin>
<meta name="theme-color" content="#FFFFFF">{extra_head}
{ADS}
<style>{d.FONT_SITE}{PAGE_CSS}</style>
<script src="/visit.js" defer></script>
</head>
<body>
<main>
  <div class="top">
    <a href="{HOST}/" aria-label="BGameWorld printables"><img src="/logo.webp" alt="BGameWorld" width="602" height="348"></a>
    <nav aria-label="Site"><a href="{HOST}/">Printables</a><a href="https://bgameworld.com/">Play games</a><a href="https://bgameworld.com/about/">About</a></nav>
  </div>
{body}
  <footer><span>&copy; 2026 BGameWorld. Free to print for home and classroom use.</span><span><a href="https://bgameworld.com/privacy/">Privacy</a> &middot; <a href="https://bgameworld.com/contact/">Contact</a></span></footer>
</main>
</body>
</html>
"""

KIND_NAME = {"search": "Word searches", "scramble": "Word scrambles", "ladder": "Word ladders"}

def play_link(p, medium):
    g_ = d.game(GAME[p["kind"]])
    return f'{g_["url"]}/?utm_source=printables&utm_medium={medium}&utm_campaign={p["slug"]}'

def detail_page(p, words_text):
    g_ = d.game(GAME[p["kind"]])
    lvl = {"kids": " for kids", "large": " in large print", "adult": ""}[p["level"]]
    desc = (f'Free printable {p["title"].lower()} with an answer key: {what(p)} about {p["theme"]}. '
            f'Download the PDF and print at home or in class, or play {g_["name"]} online free.')
    canonical = f'{HOST}/{p["slug"]}/'
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CreativeWork", "name": p["title"], "description": desc,
                         "url": canonical, "image": f'{HOST}/{p["slug"]}/preview.jpg', "isAccessibleForFree": True,
                         "learningResourceType": "Worksheet", "encodingFormat": "application/pdf"})
    pdf = f'{p["slug"]}.pdf'
    others = [q for q in P if q is not p][:6]
    cards = "".join(f'<li><a href="{HOST}/{q["slug"]}/"><img src="{HOST}/{q["slug"]}/preview.jpg" alt="" loading="lazy" width="850" height="1100"><span><b>{E(q["title"])}</b><small>{KIND_NAME[q["kind"]]}</small></span></a></li>' for q in others)
    body = f"""  <p class="crumb"><a href="{HOST}/">Free printables</a> / {KIND_NAME[p["kind"]]}</p>
  <div class="one" style="--c:{p["color"]}">
    <a href="{pdf}"><img class="sheetimg" src="preview.jpg" alt="{E(p["title"])} printable sheet" width="1020" height="1320"></a>
    <div>
      <p class="meta">Free printable{E(lvl)} &middot; PDF &middot; 2 pages</p>
      <h1>{E(p["title"])}</h1>
      <p class="lede">{what(p).capitalize()} about {E(p["theme"])}, on one US Letter page, with the answer key on page 2. It prints fine on A4 too.</p>
      <a class="btn" href="{pdf}" download>Download the PDF</a>
      <a class="btn ghost" href="{play_link(p, "page")}">Play it online, no printing</a>
      <div class="box"><strong>{ {"search": "Words to find", "scramble": "What's inside", "ladder": "The ladders"}[p["kind"]] }</strong>{words_text}</div>
    </div>
  </div>
  <h2>How to use it</h2>
  <ul>
    <li>Open the PDF and print page 1. Keep page 2, the answer key, for checking.</li>
    <li>Print at 100% or "fit to page". Black and white is fine.</li>
    <li>For a classroom, print as many copies as you need. It's free for home and classroom use.</li>
  </ul>
  <h2>Rather play on your phone?</h2>
  <p>{E(g_["name"])} has a new puzzle every day, free in your browser, with no download and no sign-up. <a href="{play_link(p, "text")}">Play today's {E(g_["name"])}</a>, or try every game at <a href="https://bgameworld.com/?utm_source=printables&utm_medium=text&utm_campaign={p["slug"]}">bgameworld.com</a>.</p>
  <h2>More free printables</h2>
  <ul class="cards">{cards}</ul>
"""
    title = f'{p["title"]} (Free Printable PDF with Answer Key) | BGameWorld'
    return page_shell(title, desc, canonical, f'{HOST}/pins/{p["slug"]}-a.jpg', body, f'\n<script type="application/ld+json">{jsonld}</script>')

def index_page():
    sections = ""
    for kind in ("search", "scramble", "ladder"):
        items = [p for p in P if p["kind"] == kind]
        cards = "".join(f'<li><a href="{HOST}/{p["slug"]}/"><img src="{HOST}/{p["slug"]}/preview.jpg" alt="" loading="lazy" width="850" height="1100"><span><b>{E(p["title"])}</b><small>{TAG[p["level"]]} &middot; {what(p)}</small></span></a></li>' for p in items)
        sections += f'  <h2>{KIND_NAME[kind]}</h2>\n  <ul class="cards">{cards}</ul>\n'
    body = f"""  <h1>Free printable puzzles</h1>
  <p class="lede">Word searches, word scrambles and word ladders to print at home or in class, each with an answer key. All free. Prefer a screen? Every puzzle type has a free daily version at <a href="https://bgameworld.com/?utm_source=printables&utm_medium=text&utm_campaign=index">bgameworld.com</a>.</p>
{sections}"""
    verify = f'\n<meta name="p:domain_verify" content="{E(VERIFY)}">' if VERIFY else ""
    return page_shell("Free Printable Word Searches and Word Puzzles | BGameWorld", "Free printable word searches, word scrambles and word ladders with answer keys: Christmas, winter and more. Print at home or in class.",
                      f"{HOST}/", f'{HOST}/pins/{P[0]["slug"]}-a.jpg', body, verify)

# ------------------------------------------------------------------ build
def main():
    OUT.mkdir(exist_ok=True); (OUT / "pins").mkdir(exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp())
    built = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 816, "height": 1056}, device_scale_factor=1.25)
        for i, p in enumerate(P):
            page1, page2 = build(p, 7000 + 13 * i)
            folder = OUT / p["slug"]; folder.mkdir(exist_ok=True)
            doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{SHEET_CSS}</style></head><body>{page1}{page2}</body></html>'
            f = tmp / "s.html"; f.write_text(doc); pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
            # nothing may spill off a sheet
            spill = pg.evaluate("""() => [...document.querySelectorAll('.sheet')].map(s => { const r = s.getBoundingClientRect(), f = s.querySelector('.foot').getBoundingClientRect();
                return [...s.children].filter(c => !c.classList.contains('foot')).filter(c => c.getBoundingClientRect().bottom > f.top - 4 || c.getBoundingClientRect().right > r.right)
                  .map(c => c.className + ' by ' + Math.round(Math.max(c.getBoundingClientRect().bottom - f.top + 4, c.getBoundingClientRect().right - r.right))) })""")
            assert not any(x for x in spill), (p["slug"], spill)
            pg.pdf(path=str(folder / f'{p["slug"]}.pdf'), width="8.5in", height="11in", print_background=True)
            pg.locator(".sheet").first.screenshot(path=str(tmp / "p1.png"))
            from PIL import Image
            Image.open(tmp / "p1.png").convert("RGB").save(folder / "preview.jpg", quality=86)
            crop_sel = {"search": ".gwrap", "scramble": ".rows", "ladder": ".ladders"}[p["kind"]]
            pg.locator(".sheet").first.locator(crop_sel).screenshot(path=str(tmp / f'{p["slug"]}-crop.png'))
            if p["kind"] != "search":            # show the first few, big, rather than the whole list tiny
                im = Image.open(tmp / f'{p["slug"]}-crop.png'); w, h = im.size
                im.crop((0, 0, int(w * .62), int(h * .5)) if p["kind"] == "scramble" else (0, 0, w, int(h * .5))).save(tmp / f'{p["slug"]}-crop.png')
            built.append(p)
        pp = b.new_page(viewport={"width": 500, "height": 750}, device_scale_factor=2)
        for p in built:
            for v, html in (("a", pin_a(p)), ("b", pin_b(p, tmp / f'{p["slug"]}-crop.png'))):
                f = tmp / "pin.html"; f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{PIN_CSS}</style></head><body>{html}</body></html>')
                pp.goto(f"file://{f}"); pp.evaluate("document.fonts.ready"); pp.wait_for_timeout(150)
                over = pp.evaluate("() => { const h = document.querySelector('h1, .top b'); return h ? h.getBoundingClientRect().height : 0 }")
                assert over < 200, (p["slug"], v, "title too tall", over)
                pp.locator(".pin").screenshot(path=str(OUT / "pins" / f'{p["slug"]}-{v}.jpg'), type="jpeg", quality=88)
        b.close()
    shutil.rmtree(tmp)
    # pages
    for p in P:
        if p["kind"] == "search":
            wt = '<ul class="words">' + "".join(f"<li>{E(w.replace('_', ' '))}</li>" for w in sorted(p["words"].split())) + "</ul>"
        elif p["kind"] == "scramble":
            wt = f'<p style="margin:4px 0 0">{p["count"]} scrambled words about {E(p["theme"])}{", with the first letter given" if p["level"] == "kids" else ""}. Answers on page 2.</p>'
        else:
            wt = '<p style="margin:4px 0 0">' + ", ".join(f'{a} to {b_}' for a, b_ in (x.split("-") for x in p["words"].split())) + ". Answers on page 2.</p>"
        (OUT / p["slug"] / "index.html").write_text(detail_page(p, wt))
    (OUT / "index.html").write_text(index_page())
    urls = [f"{HOST}/"] + [f'{HOST}/{p["slug"]}/' for p in P]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"  <url><loc>{u}</loc><lastmod>2026-11-29</lastmod></url>\n" for u in urls) + "</urlset>\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {HOST}/sitemap.xml\n")
    pins()

def pins():
    """Launch day: one Pin in each of the three feeds (Pinterest may not accept an empty feed). Then two a day,
    08:00 and 20:00 UTC, alternating design A of each sheet with design B of the sheet 7 places on."""
    from itertools import zip_longest
    out = []
    n = len(P)
    A = [("a", p) for p in P]; B = [("b", P[(i + 7) % n]) for i in range(n)]
    first = [next(x for x in A if x[1]["board"] == b_) for b_ in ("word-searches", "word-puzzles", "kids")]
    queue = first + [x for pair in zip_longest([x for x in A if x not in first], B) for x in pair if x]
    times = [f"{START.isoformat()}T08:00:00Z", f"{START.isoformat()}T14:00:00Z", f"{START.isoformat()}T14:00:00Z"]
    for k in range(len(queue) - 3):
        times.append(f"{(START + dt.timedelta(days=1 + k // 2)).isoformat()}T{(8, 20)[k % 2]:02d}:00:00Z")
    for (v, p), at in zip(queue, times):
        if True:
            img = OUT / "pins" / f'{p["slug"]}-{v}.jpg'
            lvl = {"kids": " for Kids", "large": "", "adult": ""}[p["level"]]
            if v == "a":
                title = f'Free Printable {p["title"]} with Answer Key'
            else:
                title = {"search": f'{p["title"]} Printable: Can You Find All {p["count"]} Words?',
                         "scramble": f'{p["title"]} Printable: {p["count"]} Words to Unscramble',
                         "ladder": f'{p["title"]} Printable: {p["count"]} Brain Teasers'}[p["kind"]]
            desc = (f'Free printable {p["title"].lower()}: {what(p)} about {p["theme"]}, with the answer key on page 2. '
                    f'Print it at home or for the classroom, or tap to play online free. '
                    + {"search": "Word search puzzle, printable activity, holiday fun, brain game.",
                       "scramble": "Word scramble worksheet, printable word game, holiday activity.",
                       "ladder": "Word ladder puzzles, printable brain teasers, word game for adults and teens."}[p["kind"]]
                    + (" Easy puzzle for kids, classroom activity." if p["level"] == "kids" else "")
                    + (" Large print, easy to read." if p["level"] == "large" else ""))
            pid = f'pp-{p["slug"]}-{v}'
            out.append({"id": pid, "at": at, "board": p["board"], "title": title[:100],
                        "description": desc[:500], "link": f'{HOST}/{p["slug"]}/?utm_source=pinterest&utm_medium=social&utm_campaign=printables&utm_content={pid}',
                        "image": f'{HOST}/pins/{p["slug"]}-{v}.jpg', "bytes": img.stat().st_size})
    out.sort(key=lambda x: x["at"])
    assert len({x["id"] for x in out}) == len(out) == 2 * n
    (SITE / "src" / "printpins.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "Pins,", out[0]["at"], "->", out[-1]["at"])

if __name__ == "__main__":
    main()


# ------------------------------------------------------------------ Pinterest bulk upload (no claimed website needed)
# Pinterest only auto-publishes RSS feeds from a claimed site, and printables.bgameworld.com couldn't be
# claimed, so the Pins go up through Settings > Import content > Upload .csv instead: up to 200 Pins per file,
# each with its own publish time. Columns as Pinterest's bulk upload guide gives them.
CSV_COLS = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]
SEASON_FIRST = ("christmas", "nutcracker", "holiday")          # these go out first, before Christmas

def fix_case(t):
    for w in ("Christmas", "New Year's Eve", "Nutcracker", "Santa"): t = re.sub(re.escape(w), w, t, flags=re.I)
    return t

def keywords(p):
    theme = p.get("theme", "").lower()
    kind = {"search": "word search", "scramble": "word scramble", "ladder": "word ladder"}[p["kind"]]
    ks = [f"{theme} {kind}", f"printable {kind}", f"free printable {kind}", f"{kind} with answer key", f"{theme} activity"]
    if p["level"] == "kids": ks += [f"{kind} for kids", "kids printable", "classroom activity"]
    if p["level"] == "large": ks += [f"large print {kind}", "large print puzzles"]
    return ", ".join(dict.fromkeys(ks))

def bulk_csv(path, first="2026-12-10T14:00", hours=(8, 14, 20)):
    """Re-dates src/printpins.json (Christmas sheets first, 3 a day) and writes the Pinterest bulk-upload CSV."""
    import csv
    pins_ = json.load(open(SITE / "src" / "printpins.json"))
    by_slug = {p["slug"]: p for p in P}
    def sheet(x): return by_slug[x["id"][3:-2]]
    early = [x for x in pins_ if any(s in x["id"] for s in SEASON_FIRST)]
    late = [x for x in pins_ if x not in early]
    def spread(xs):                       # a sheet's two designs as far apart as possible: all A designs, then all B
        return sorted(xs, key=lambda x: (x["id"].endswith("-b"), xs.index(x)))
    order = spread(early) + spread(late)
    t = dt.datetime.fromisoformat(first)
    times = []
    while len(times) < len(order):
        if t.hour in hours and t >= dt.datetime.fromisoformat(first): times.append(t)
        t += dt.timedelta(hours=1)
    rows = []
    for x, at in zip(order, times):
        x["at"] = at.strftime("%Y-%m-%dT%H:%M:00Z")
        p = sheet(x)
        rows.append({"Title": x["title"][:100], "Media URL": x["image"], "Pinterest board": BOARDS[x["board"]][0], "Thumbnail": "",
                     "Description": fix_case(x["description"])[:500], "Link": x["link"], "Publish date": at.strftime("%Y-%m-%dT%H:%M:00"), "Keywords": keywords(p)})
    pins_.sort(key=lambda x: x["at"])
    (SITE / "src" / "printpins.json").write_text(json.dumps(pins_, indent=1, ensure_ascii=False))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS); w.writeheader(); w.writerows(rows)
    assert len(rows) <= 200 and all((OUT / "pins" / r["Media URL"].rsplit("/", 1)[1]).exists() for r in rows)
    return rows
