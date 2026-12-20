"""Paid Christmas puzzle packs for the BGameWorld shop (sold on Gumroad): 150 puzzles each,
45 easy, 60 medium and 45 hard. Each PDF prints, and can also be solved on a phone, tablet or
computer: answer boxes and word-list tick boxes are fillable form fields (they print blank), and
the contents, footers and answer keys link to each other.

    python3 shop_packs.py OUT_DIR [slug ...]     # build the PDFs (all packs, or just these)
    python3 shop_packs.py OUT_DIR --covers       # re-render with new covers, reusing the cached puzzles

Never write the PDFs inside this repo: it is public, and the site serves its files.

Each pack: cover, contents page (one column per level, printing, licence), the puzzles in three
levels with a divider page before each, then the answers four to a page. US Letter, also prints
on A4 with "fit to page". Grids, scrambles and ladders use the same generators and checks as
the free printables (printables.py): one answer per scramble, real-word shortest ladders, every
search word found exactly once and no rude words in the filler letters.
"""
import sys, json, random, zipfile, itertools, pathlib, tempfile, functools
from collections import defaultdict
from playwright.sync_api import sync_playwright
import gamedata as g, design as d, printables as pr, shop_bank as B, shop_words as W

E = d.e
SITE = d.SITE
PICS = pathlib.Path("/home/claude/design-xmas/pics")        # drawn pictures (fallback covers)
PHOTOS = pathlib.Path("/home/claude/shop_photos")            # photo covers: <slug>.jpg (+ credits.json)
CACHE = pathlib.Path("/home/claude/shop_cache")
COLORS = ["#C8102E", "#1E7B4F", "#2F6FD1", "#9A5B2E", "#6B3FA0", "#B7410E"]
LEVEL_COLOR = {"easy": "#1E7B4F", "medium": "#B7791F", "hard": "#C8102E"}
LEVELS = [("easy", 45), ("medium", 60), ("hard", 45)]

g._dist = functools.lru_cache(None)(g._dist)                 # ladder distances, computed once per word

PACKS = [
    dict(slug="christmas-puzzle-pack", title="Christmas Puzzle Pack", price="$9", pic="bauble-branches",
         sub="150 Christmas puzzles for grown-ups: word searches, word scrambles and word ladders, from easy to hard",
         chips=["150 puzzles", "Print or solve on screen", "Answer keys"]),
    dict(slug="large-print-christmas-word-search", title="Large Print Christmas Word Search", price="$9", pic="snowy-cabin",
         sub="150 Christmas word searches with big, clear letters, from easy to hard",
         chips=["150 puzzles", "Large print", "Print or solve on screen"]),
    dict(slug="kids-christmas-activity-pack", title="Kids Christmas Activity Pack", price="$7", pic="snowman-day",
         sub="150 Christmas puzzles for ages 6 to 10: word searches and word scrambles, from easy to hard",
         chips=["150 puzzles", "Ages 6 to 10", "Print or solve on screen"]),
    dict(slug="christmas-word-ladders", title="Christmas Word Ladders", price="$6", pic="christmas-village",
         sub="900 Christmas word ladders on 150 pages, from easy to hard. Change one letter at a time",
         chips=["900 ladders", "Print or solve on screen", "Answer keys"]),
    dict(slug="christmas-word-search-book", title="Christmas Word Search Book", price="$12", pic="christmas-village",
         sub="150 Christmas and winter word searches, from easy to hard",
         chips=["150 puzzles", "Print or solve on screen", "Answer keys"]),
]
def levels_of(pack): return pack.get("levels", LEVELS)

# ------------------------------------------------------------------ levels
D2 = [(0, 1), (1, 0)]
D3 = [(0, 1), (1, 0), (1, 1)]
D8 = pr.DIR8
HOW = {2: "across and down", 3: "across, down and diagonally", 8: "across, down, diagonally and backwards"}
SEARCH = {  # (grid size, directions, words, cell px)
    "adult": {"easy": (12, D3, 12, 40), "medium": (15, D8, 16, 32), "hard": (17, D8, 22, 28)},
    "large": {"easy": (10, D2, 10, 50), "medium": (12, D3, 12, 42), "hard": (13, D8, 15, 35)},
    "kids":  {"easy": (8, D2, 8, 58), "medium": (10, D2, 10, 48), "hard": (12, D3, 12, 41)},
    "book":  {"easy": (13, D3, 14, 37), "medium": (15, D8, 18, 31), "hard": (17, D8, 24, 27)},
}
SCRAMBLE = {  # (words, shortest, longest, first letter shown)
    "adult": {"easy": (10, 4, 6, False), "medium": (12, 6, 8, False), "hard": (12, 8, 11, False)},
    "kids":  {"easy": (8, 3, 5, True), "medium": (8, 4, 6, True), "hard": (8, 6, 9, False)},
}
LADDER_MOVES = {"easy": (3,), "medium": (4, 5), "hard": (6, 7)}

# ------------------------------------------------------------------ word choosing
_ANA = defaultdict(set)
for _w in pr._DICT: _ANA["".join(sorted(_w.lower()))].add(_w.lower())
@functools.lru_cache(None)
def scramble_ok(w):
    if not w.isalpha() or _ANA["".join(sorted(w.lower()))] - {w.lower()}: return False
    try: g.derange(w, 1); return True
    except ValueError: return False

def hides(a, b):
    a, b = a.replace("_", ""), b.replace("_", "")
    return a in b or a[::-1] in b or b in a or b[::-1] in a

def pick_words(words, k, n, rnd):
    """k words that fit an n x n grid and don't hide inside each other, or None."""
    cand = [w for w in words.split() if 3 <= len(w.replace("_", "")) <= n]
    rnd.shuffle(cand); out = []
    for w in cand:
        if not any(hides(w, x) for x in out): out.append(w)
        if len(out) == k: return out
    return None

def pick_scramble(words, k, lo, hi, rnd, used):
    cand = [w for w in words.split() if lo <= len(w) <= hi and w not in used and scramble_ok(w)]
    rnd.shuffle(cand)
    return cand[:k] if len(cand) >= k else None

def rota(cats, start):
    return cats[start % len(cats):] + cats[:start % len(cats)]

# ------------------------------------------------------------------ ladders
@functools.lru_cache(None)
def ladder_pool(seed=2026):
    """{moves: [(a, b), ...]}: a Christmas word to a common word, shortest route, all real words."""
    themed = [w.lower() for w in dict.fromkeys(W.LADDER_WORDS) if len(w) == 4 and w.lower() in g.CORE4]
    common = sorted(g.CORE4, key=lambda w: -g.freq(w))[:700]
    pool = defaultdict(list)
    for a in themed:
        da = g._dist(a)
        for b in common:
            m = da.get(b)
            if b != a and m and 3 <= m <= 7: pool[m].append((a.upper(), b.upper()))
    rnd = random.Random(seed)
    for m in pool: rnd.shuffle(pool[m])
    return pool

class Ladders:
    """Hands out ladders so no pair repeats and no word appears twice on one sheet."""
    def __init__(self): self.used = set(); self.uses = defaultdict(int); self.pool = ladder_pool(); self.ptr = defaultdict(int)
    def sheet(self, level, rnd):
        out, ends = [], set()
        moves = LADDER_MOVES[level]
        for i in range(6):
            m = moves[i % len(moves)]
            L = self.pool[m]
            for j in range(len(L)):
                a, b = L[(self.ptr[m] + j) % len(L)]
                if (a, b) in self.used or a in ends or b in ends or self.uses[a] >= 12 or self.uses[b] >= 3: continue
                path = g.ladder_path(a.lower(), b.lower())
                try: g.ladder_ok(path)
                except AssertionError: continue
                self.used.add((a, b)); self.uses[a] += 1; self.uses[b] += 1; ends |= {a, b}
                self.ptr[m] = (self.ptr[m] + j + 1) % len(L)
                out.append(path); break
            else: raise RuntimeError(f"ran out of {m}-move ladders")
        return sorted(out, key=len)

# ------------------------------------------------------------------ puzzle specs
def mix(*groups):
    tagged = [((i + 0.5) / len(grp), k, x) for k, grp in enumerate(groups) for i, x in enumerate(grp)]
    return [x for _, _, x in sorted(tagged, key=lambda t: (t[0], t[1]))]

# Scramble sheets draw from a group of categories, so every level has enough words of the right length.
ADULT_GROUPS = [
    ("Around the Tree", ["Christmas Tree", "Deck the Halls", "Christmas Lights", "Gifts and Wrapping", "Stocking Stuffers"]),
    ("The Christmas Kitchen", ["Christmas Dinner", "Holiday Baking", "Christmas Cookies", "Gingerbread House", "Hot Drinks", "Candy Shop", "Pantry Spices"]),
    ("Out in the Snow", ["Winter Wonderland", "Snowy Day", "Winter Sports", "Ice Skating", "Snowman", "Sleigh Ride", "Winter Clothes"]),
    ("Santa and His Helpers", ["Santa Claus", "Reindeer Night", "Santa's Workshop", "Toys and Games", "Christmas Eve", "Christmas Morning"]),
    ("Songs and Stories", ["Carols and Choirs", "Music of Christmas", "The Nativity", "Angels", "Nutcracker Ballet", "Christmas Card"]),
    ("Nature in Winter", ["Winter Birds", "Polar Animals", "Evergreen Forest", "Holly and Ivy"]),
    ("Holiday Celebrations", ["Christmas Market", "Christmas Village", "Christmas Around the World", "Family Visit", "Christmas Wishes",
                              "Merry and Bright", "New Year's Eve", "Holiday Travel", "By the Fire", "Cozy Evening", "Winter Fun"]),
]
KIDS_GROUPS = [
    ("Santa's Sleigh", ["Santa", "Reindeer", "Elves", "North Pole", "Christmas Eve", "Stockings"], ["Santa Claus", "Reindeer Night", "Santa's Workshop", "Christmas Eve"]),
    ("Snow Fun", ["Snowman", "Snow Day", "Sledding", "Snowflakes", "Ice Skating", "Winter Clothes"], ["Snowy Day", "Winter Wonderland", "Snowman", "Winter Sports", "Ice Skating", "Winter Clothes"]),
    ("Yummy Treats", ["Cookies", "Hot Cocoa", "Gingerbread", "Baking Day", "Candy"], ["Christmas Cookies", "Candy Shop", "Gingerbread House", "Holiday Baking", "Christmas Dinner"]),
    ("Winter Animals", ["Penguins", "Polar Bears", "Winter Animals"], ["Polar Animals", "Winter Birds", "Evergreen Forest"]),
    ("Presents and Toys", ["Presents", "Wrapping", "Toys", "Party"], ["Toys and Games", "Gifts and Wrapping", "Stocking Stuffers", "Christmas Morning"]),
    ("Tree and Lights", ["Christmas Tree", "Lights", "Bells", "Angels", "Nativity"], ["Christmas Tree", "Deck the Halls", "Christmas Lights", "Angels"]),
]
_RANK = {w: i for i, w in enumerate(sorted(g.FREQ, key=lambda w: -g.FREQ[w]))}
def kid_word(w): return _RANK.get(w.lower(), 10 ** 9) < 20000      # only everyday words for kids

def scramble_groups(kind):
    adult = dict(B.ADULT); kids = dict(B.KIDS)
    if kind == "adult":
        return [(n, " ".join(adult[c] for c in cats)) for n, cats in ADULT_GROUPS]
    out = []
    for n, kc, ac in KIDS_GROUPS:
        ws = " ".join(kids[c] for c in kc).split() + [w for c in ac for w in adult[c].split() if kid_word(w)]
        out.append((n, " ".join(dict.fromkeys(ws))))
    out.append(("Christmas Break Fun", B.KIDS_FUN))
    return out

def specs(pack):
    s = pack["slug"]; rnd = random.Random(len(s) * 7919)
    seen = defaultdict(int); col = itertools.cycle(COLORS); lad = Ladders(); scr_used = defaultdict(set)
    def name(n):
        seen[n] += 1; return n if seen[n] == 1 else f"{n} {seen[n]}"
    def search(cats, kind, level, i):
        n, dirs, k, cell = SEARCH[kind][level]
        lvl = f"{kind}-{n}-{len(dirs)}"; pr.LEVEL[lvl] = (n, dirs, HOW[len(dirs)])
        for cname, words in rota(cats, i):
            for _ in range(3):                         # a few word choices per theme before moving on
                ws = pick_words(words, k, n, rnd)
                if not ws: break
                try: grid, place = pr.make_search([w.replace("_", "") for w in ws], lvl, rnd.randrange(10 ** 6))
                except RuntimeError: continue
                return dict(type="search", kind=kind, level=level, title=name(cname), words=ws, n=n, dirs=dirs, cell=cell,
                            color=next(col), grid=grid, place=place)
        raise RuntimeError(("no category fits", kind, level))
    def scramble(cats, kind, level, i):
        k, lo, hi, hint = SCRAMBLE[kind][level]
        for cname, words in rota(cats, i):
            ws = pick_scramble(words, k, lo, hi, rnd, scr_used[level])
            if ws:
                scr_used[level].update(ws)
                return dict(type="scramble", kind=kind, level=level, title=name(cname), theme=cname, words=ws, hint=hint, color=next(col))
        if scr_used[level]:                            # every word of this length used once: start a second round
            scr_used[level].clear(); return scramble(cats, kind, level, i)
        raise RuntimeError(("no category fits scramble", kind, level))
    def ladder(level):
        return dict(type="ladder", kind="adult", level=level, title=name("Christmas Word Ladders"), paths=lad.sheet(level, rnd), color=next(col))
    out = []
    for li, (level, count) in enumerate(levels_of(pack)):
        if s == "christmas-puzzle-pack":
            a, b = count // 2, count * 3 // 10; c = count - a - b
            grp = mix([search(B.ADULT[:46], "adult", level, li * 50 + i) for i in range(a)],
                      [scramble(scramble_groups("adult"), "adult", level, i) for i in range(b)],
                      [ladder(level) for i in range(c)])
        elif s == "large-print-christmas-word-search":
            grp = [search(B.ADULT[:46], "large", level, li * 40 + i) for i in range(count)]
        elif s == "christmas-word-search-book":
            grp = [search(B.ADULT, "book", level, li * 61 + i * 3 + 5) for i in range(count)]
        elif s == "kids-christmas-activity-pack":
            a = count * 7 // 10; b = count - a
            grp = mix([search(B.KIDS, "kids", level, li * 30 + i) for i in range(a)],
                      [scramble(scramble_groups("kids"), "kids", level, i) for i in range(b)])
        else:
            grp = [ladder(level) for i in range(count)]
        out += grp
    for i, p in enumerate(out, 1): p["num"] = i
    return out

# ------------------------------------------------------------------ sheets
CUR = {}
KICK = {"search": "Word search", "scramble": "Word scramble", "ladder": "Word ladders"}
SHEET_EXTRA = """
.kick{display:flex;gap:10px;align-items:center;margin:16px 0 0;font:700 13px/1 "Libre Franklin";letter-spacing:.08em;text-transform:uppercase;color:#4A4A4A}
.kick .lv{color:#fff;background:var(--lv);border-radius:999px;padding:5px 10px;letter-spacing:.1em}
.kick+h1{margin-top:8px}
a{color:inherit;text-decoration:none}
.foot a{color:#121212;font-weight:700;border-bottom:1px solid #9a9a9a}
.bank li.cbx:before{display:none}.bank li .cb{display:inline-block;width:.8em;height:.8em;border:1.4px solid #121212;border-radius:2px;margin-right:8px;vertical-align:-1px}
.line{display:flex;align-items:stretch}.line .hl{flex:none;padding-right:4px}.line .fill{flex:1}
.kc .back{position:absolute;right:8px;top:8px;z-index:2;font:700 10px/1 "Libre Franklin";color:#2F6FD1;border:1px solid #2F6FD1;border-radius:999px;padding:4px 8px;background:#fff}
.toc a.e{display:flex;min-width:0}.toc>div{min-width:0}
"""

def footer(p):
    return (f'<div class="foot"><div><b>{E(CUR["title"])}</b> &middot; {CUR["unit"]} {p["num"]} of {CUR["total"]} &middot; {p["level"].capitalize()}<br>'
            f'&copy; 2026 BGameWorld &middot; For personal and classroom use</div><div><a href="#a{p["num"]}">See the answer</a><br><b>bgameworld.com</b></div></div>')

def kicker(p):
    return f'<div class="kick" style="--lv:{LEVEL_COLOR[p["level"]]}"><span class="lv">{p["level"]}</span><span>{KICK[p["type"]]} &middot; No. {p["num"]}</span></div>'

def search_sheet(p, grid, place, answers):
    n, cell = p["n"], p["cell"]; fs = round(cell * (0.6 if p["kind"] in ("adult", "book") else 0.62))
    rows = "".join("<tr>" + "".join(f'<td style="width:{cell}px;height:{cell}px;font-size:{fs}px">{ch}</td>' for ch in r) + "</tr>" for r in grid)
    label = {x.replace("_", ""): x.replace("_", " ") for x in p["words"]}
    words = sorted(place, key=lambda w: label[w])
    if answers:
        lines = "".join(f'<line x1="{(c[0][1] + .5) * cell}" y1="{(c[0][0] + .5) * cell}" x2="{(c[-1][1] + .5) * cell}" y2="{(c[-1][0] + .5) * cell}" stroke="var(--c)" stroke-opacity=".32" stroke-width="{cell * .72}" stroke-linecap="round"/>' for c in place.values())
        svg = f'<svg width="{n * cell}" height="{n * cell}">{lines}</svg>'
        return f'<div class="sheet ans" style="--c:{p["color"]}"><h1>No. {p["num"]}: {E(p["title"])}</h1><div class="bar"></div><div class="gwrap"><table class="grid">{rows}</table>{svg}</div></div>'
    bs = {"adult": "15px", "book": "15px", "large": "19px", "kids": "20px"}[p["kind"]]
    cols = 4 if len(words) > 16 else 3
    if cols == 4: bs = "14px"
    bank = f'<div class="bank" style="--cols:{cols};--bs:{bs}"><b>Find these {len(words)} words</b><ul>{"".join(f'<li class="cbx"><span class="cb" data-f="cb"></span>{E(label[w])}</li>' for w in words)}</ul></div>'
    how = f'<p class="how">Find all {len(words)} words hidden in the grid. Words go {HOW[len(p["dirs"])]}.</p>'
    return (f'<div class="sheet" id="p{p["num"]}" style="--c:{p["color"]}">{pr.head()}{kicker(p)}<h1>{E(p["title"])}</h1><div class="bar"></div>{how}'
            f'<div class="gwrap"><table class="grid">{rows}</table></div>{bank}{footer(p)}</div>')

def scramble_sheet(p, items, answers):
    rows = ""
    for i, (s, w) in enumerate(items, 1):
        tiles = "".join(f"<span>{ch}</span>" for ch in s)
        if answers: line = E(w)
        elif p["hint"]: line = f'<span class="hl">{E(w[0])}</span><span class="fill" data-f="t" data-max="{len(w) - 1}"></span>'
        else: line = f'<span class="fill" data-f="t" data-max="{len(w)}"></span>'
        rows += f'<div class="row"><span class="n">{i}</span><span class="tiles">{tiles}</span><span class="line">{line}</span></div>'
    if answers:
        return f'<div class="sheet ans" style="--c:{p["color"]}"><h1>No. {p["num"]}: {E(p["title"])}</h1><div class="bar"></div><div class="rows">{rows}</div></div>'
    how = f'Unscramble each word. Every answer goes with the theme: {E(p["theme"])}.' + (" The first letter is there to help you." if p["hint"] else "")
    return (f'<div class="sheet" id="p{p["num"]}" style="--c:{p["color"]}">{pr.head()}{kicker(p)}<h1>{E(p["title"])}</h1><div class="bar"></div><p class="how">{how}</p>'
            f'<div class="rows">{rows}</div>{footer(p)}</div>')

def ladder_sheet(p, answers):
    def word(w, cls="", f=""): return f'<div class="lw {cls}"{f}>{"".join(f"<span>{ch}</span>" for ch in w)}</div>'
    blocks = ""
    for i, path in enumerate(p["paths"], 1):
        mid = "".join(word(w) if answers else word(" " * len(w), "blank", f' data-f="comb" data-max="{len(w)}"') for w in path[1:-1])
        blocks += f'<div class="lad"><span class="lk">Ladder {i} &middot; {len(path) - 1} moves</span>{word(path[0], "end")}{mid}{word(path[-1], "end")}</div>'
    if answers:
        return (f'<div class="sheet ans" style="--c:{p["color"]}"><h1>No. {p["num"]}: {E(p["title"])}</h1><div class="bar"></div><div class="ladders">{blocks}</div>'
                f'<p class="note">These are the shortest routes. Another route with the same number of steps counts too.</p></div>')
    how = "Change one letter at a time to turn the top word into the bottom word. Every step must be a real word, and each dashed row is one step."
    return (f'<div class="sheet" id="p{p["num"]}" style="--c:{p["color"]}">{pr.head()}{kicker(p)}<h1>{E(p["title"])}</h1><div class="bar"></div><p class="how">{how}</p>'
            f'<div class="ladders">{blocks}</div>{footer(p)}</div>')

def make(p, seed):
    if p["type"] == "search":
        return search_sheet(p, p["grid"], p["place"], False), search_sheet(p, p["grid"], p["place"], True)
    if p["type"] == "scramble":
        items = [(g.derange(w, seed + i), w) for i, w in enumerate(p["words"])]
        return scramble_sheet(p, items, False), scramble_sheet(p, items, True)
    for path in p["paths"]: g.ladder_ok(path)
    return ladder_sheet(p, False), ladder_sheet(p, True)

# ------------------------------------------------------------------ pack pages
PACK_CSS = """
.cover{width:8.5in;height:11in;position:relative;overflow:hidden;background:#0B1534;color:#fff;page-break-after:always;font-family:"Libre Franklin",sans-serif}
.cover img.pic{width:8.5in;height:6.1in;object-fit:cover;display:block}
.cover .fade{position:absolute;left:0;right:0;top:4.9in;height:1.25in;background:linear-gradient(rgba(11,21,52,0),#0B1534)}
.cover .body{padding:.1in .7in 0}
.cover .brand img{width:96px;background:#fff;border-radius:8px;padding:4px 8px;display:block}
.cover h1{font:700 56px/1.02 "Zilla Slab",serif;margin:16px 0 12px;letter-spacing:-.01em}
.cover p{font:500 19px/1.4 "Libre Franklin";color:#D5DCEE;margin:0 0 20px;max-width:6.6in}
.cover .chips{display:flex;gap:10px;flex-wrap:wrap}
.cover .chips span{border:2px solid #F2C14E;color:#F2C14E;border-radius:999px;padding:8px 16px;font:700 16px/1 "Libre Franklin"}
.cover .lights{position:absolute;left:0;right:0;top:6.06in;height:22px;background-image:radial-gradient(circle at 14px 10px,#FF4D5E 5px,transparent 6px),radial-gradient(circle at 42px 13px,#FFD45C 5px,transparent 6px),radial-gradient(circle at 70px 10px,#4BD68B 5px,transparent 6px),radial-gradient(circle at 98px 13px,#5CB8FF 5px,transparent 6px);background-size:112px 22px;background-repeat:repeat-x}
.cover .cfoot{position:absolute;left:.7in;right:.7in;bottom:.45in;border-top:1px solid #2A3A6B;padding-top:10px;display:flex;justify-content:space-between;font:500 13px/1.4 "Libre Franklin";color:#A9B6D6}
.inside{width:8.5in;height:11in;padding:.5in .6in;position:relative;page-break-after:always;color:#121212;font-family:"Libre Franklin",sans-serif}
.inside h2{font:700 30px/1.05 "Zilla Slab";margin:0 0 4px}.inside h3{font:700 15px/1.2 "Zilla Slab";margin:10px 0 2px}
.inside p{font:400 12px/1.4 "Libre Franklin";color:#333;margin:0 0 4px}
.toc{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:8px 0 2px}
.toc b.h{display:block;font:700 13px/1 "Libre Franklin";color:#fff;background:var(--lv);border-radius:6px;padding:5px 8px;margin-bottom:3px}
.toc .e{display:flex;gap:5px;font:400 9.6px/1.36 "Libre Franklin";color:#333;border-bottom:1px dotted #ddd;white-space:nowrap;overflow:hidden}
.toc .e i{font-style:normal;font-weight:700;width:19px;flex:none;color:#6B6B6B}
.toc .es.two{columns:2;column-gap:8px}.toc .es.two .e{break-inside:avoid;font-size:8.6px}
.fine{display:grid;grid-template-columns:1fr 1fr;gap:2px 24px}
.divider{width:8.5in;height:11in;display:flex;flex-direction:column;align-items:center;justify-content:center;page-break-after:always;font-family:"Libre Franklin";color:#121212;text-align:center}
.divider .lv{color:#fff;background:var(--lv);border-radius:999px;padding:10px 22px;font:800 18px/1 "Libre Franklin";letter-spacing:.14em;text-transform:uppercase}
.divider h2{font:700 64px/1 "Zilla Slab";margin:22px 0 10px}.divider p{font:500 18px/1.45 "Libre Franklin";color:#4A4A4A;max-width:5.6in}
.keys{width:8.5in;height:11in;display:grid;grid-template-columns:4.25in 4.25in;grid-template-rows:5.5in 5.5in;page-break-after:always;position:relative}
.keys .kc{width:4.25in;height:5.5in;overflow:hidden;position:relative;border-right:1px dashed #DCDCD7;border-bottom:1px dashed #DCDCD7}
.keys .kc>.sheet{transform:scale(.5);transform-origin:0 0;page-break-after:auto}
.lad .lk{font:600 12px/1 "Libre Franklin";color:#6B6B6B;text-transform:uppercase;letter-spacing:.06em}
"""
LEVEL_WORDS = {
    "easy": "Warm up with smaller puzzles and fewer words.",
    "medium": "Bigger puzzles, more words, and a few twists.",
    "hard": "The biggest puzzles in the pack. Take your time.",
}

def photo_for(pack):
    p = PHOTOS / f'{pack["slug"]}.jpg'
    if not p.exists(): return PICS / f'{pack["pic"]}.png', None
    credits = json.loads((PHOTOS / "credits.json").read_text()) if (PHOTOS / "credits.json").exists() else {}
    return p, credits.get(pack["slug"])

def cover(pack):
    pic, _ = photo_for(pack)
    return (f'<div class="cover"><img class="pic" src="file://{pic}"><div class="fade"></div><div class="lights"></div>'
            f'<div class="body"><div class="brand"><img src="file://{SITE}/logo.webp" alt=""></div>'
            f'<h1>{E(pack["title"])}</h1><p>{E(pack["sub"])}</p>'
            f'<div class="chips">{"".join(f"<span>{E(c)}</span>" for c in pack["chips"])}</div></div>'
            f'<div class="cfoot"><span>&copy; 2026 BGameWorld &middot; bgameworld.com</span><span>US Letter &middot; prints on A4 with "fit to page"</span></div></div>')

def inside(pack, items):
    cols = ""
    for level, count in levels_of(pack):
        es = "".join(f'<a class="e" href="#p{p["num"]}"><i>{p["num"]}</i>{E(p["title"])}</a>' for p in items if p["level"] == level)
        cols += f'<div style="--lv:{LEVEL_COLOR[level]}"><b class="h">{level.capitalize()}</b><div class="es{" two" if count > 40 else ""}">{es}</div></div>'
    _, credit = photo_for(pack)
    credit_line = f'<p style="margin-top:4px;color:#6B6B6B">Cover photo: {E(credit)}</p>' if credit else ""
    return (f'<div class="inside"><h2>Inside this pack</h2><p>{E(pack["sub"])}. Answers are at the back, four to a page. Tap a puzzle name to jump to it.</p>'
            f'<div class="toc">{cols}</div>'
            f'<div class="fine"><div><h3>Printing</h3><p>Print at 100% on US Letter paper. On A4, choose "Fit to page". Black and white works fine. The answer boxes print empty.</p>'
            f'<h3>Solving on a phone, tablet or computer</h3><p>Open the PDF in a reader that fills in forms: Adobe Acrobat Reader (free), Apple Books or Files, Xodo, Microsoft Edge or Chrome. '
            f'Tap a box to type an answer, tick off words as you find them, and use your reader\'s highlighter to mark words in the grid. '
            f'"See the answer" at the bottom of each puzzle jumps to its answer, and "Back to puzzle" brings you back.</p></div><div>'
            f'<h3>You may</h3><p>Print as many copies as you need for your own home or your own classroom, this year and every year.</p>'
            f'<h3>Please don\'t</h3><p>Share, upload, sell or give away the PDF file itself. Thank you for supporting a small puzzle maker.</p>'
            f'<h3>More puzzles</h3><p>New free puzzles every day at <b>bgameworld.com</b>.</p>{credit_line}</div></div></div>')

def divider(level, first, last):
    return (f'<div class="divider" style="--lv:{LEVEL_COLOR[level]}"><span class="lv">{level}</span><h2>Puzzles {first} to {last}</h2>'
            f'<p>{LEVEL_WORDS[level]}</p></div>')

def sheets(pack):
    """The puzzle and answer pages, cached so new covers don't mean new puzzles."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f'{pack["slug"]}.json'
    if f.exists() and "--covers" in sys.argv: return json.loads(f.read_text())
    items = specs(pack)
    CUR.update(title=pack["title"], unit="Sheet" if pack["slug"] == "christmas-word-ladders" else "Puzzle", total=sum(c for _, c in levels_of(pack)))
    fronts, backs = [], []
    for p in items:
        a, b = make(p, 9000 + p["num"] * 37 + len(pack["slug"]))
        fronts.append(a); backs.append(b)
    meta = [{k: p[k] for k in ("num", "title", "level", "type")} for p in items]
    data = dict(items=meta, fronts=fronts, backs=backs); f.write_text(json.dumps(data))
    return data

def build_pack(pack, out_dir, browser):
    data = sheets(pack); items = data["items"]
    body, i = "", 0
    for level, count in levels_of(pack):
        body += divider(level, i + 1, i + count) + "".join(data["fronts"][i:i + count]); i += count
    keys = ""
    for j in range(0, len(data["backs"]), 4):
        keys += '<div class="keys">' + "".join(f'<div class="kc" id="a{j + k + 1}"><a class="back" href="#p{j + k + 1}">Back to puzzle {j + k + 1}</a>{h}</div>' for k, h in enumerate(data["backs"][j:j + 4])) + "</div>"
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{pr.SHEET_CSS}{SHEET_EXTRA}{PACK_CSS}</style></head><body>'
           f'{cover(pack)}{inside(pack, items)}{body}'
           f'<div class="divider" style="--lv:#121212"><span class="lv">Answers</span><h2>{E(pack["title"])}</h2><p>Every answer, four to a page, in puzzle order.</p></div>{keys}</body></html>')
    tmp = pathlib.Path(tempfile.mkdtemp()) / "pack.html"; tmp.write_text(doc)
    page = browser.new_page(viewport=dict(width=816, height=1056)); page.emulate_media(media="print")
    page.goto(f"file://{tmp}"); page.evaluate("document.fonts.ready.then(() => 1)"); page.wait_for_timeout(600)
    pdf = out_dir / f'BGameWorld-{pack["slug"]}.pdf'
    wide = page.evaluate("document.documentElement.scrollWidth")
    assert wide <= 816, f"something is {wide}px wide; Chromium would shrink every page to fit"
    boxes = page.evaluate("""() => [...document.querySelectorAll('[data-f]')].map(e => { const r = e.getBoundingClientRect();
        return [e.dataset.f, +(e.dataset.max || 0), r.left + scrollX, r.top + scrollY, r.width, r.height]; })""")
    page.pdf(path=str(pdf), width="8.5in", height="11in", print_background=True, margin=dict(top="0", right="0", bottom="0", left="0"))
    page.close()
    add_fields(pdf, boxes)
    return pdf, items

def add_fields(pdf, boxes):
    """Turn the marked boxes into form fields. Every page is exactly 8.5 x 11 in (816 x 1056 CSS px)."""
    import fitz
    doc = fitz.open(pdf); PX = 0.75; n = 0
    for kind, mx, x, y, w, h in boxes:
        pg = int(y // 1056); y -= pg * 1056; page = doc[pg]
        r = fitz.Rect(x * PX, y * PX, (x + w) * PX, (y + h) * PX)
        wd = fitz.Widget(); n += 1; wd.field_name = f"f{n}"; wd.border_width = 0
        wd.border_color = None; wd.fill_color = None
        if kind == "cb":
            wd.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX; wd.rect = r + (-1, -1, 1, 1)
            wd.text_color = (0.78, 0.06, 0.18)
        else:
            wd.field_type = fitz.PDF_WIDGET_TYPE_TEXT; wd.text_font = "Helv"; wd.text_color = (0.07, 0.07, 0.07)
            wd.text_maxlen = mx
            if kind == "comb":
                wd.rect = r; wd.field_flags = fitz.PDF_TX_FIELD_IS_COMB; wd.text_fontsize = 15
            else:
                wd.rect = r + (2, 0, 0, 0); wd.text_fontsize = 15
        page.add_widget(wd)
    doc.save(str(pdf) + ".tmp", garbage=3, deflate=True); doc.close()
    pathlib.Path(str(pdf) + ".tmp").replace(pdf)
    return n

def main(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    assert SITE not in out.resolve().parents, "keep paid PDFs out of the public repo"
    only = [a for a in sys.argv[2:] if not a.startswith("--")]
    made = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for pack in PACKS:
            pdf = out / f'BGameWorld-{pack["slug"]}.pdf'
            if not only or pack["slug"] in only:
                pdf, items = build_pack(pack, out, b); print(pdf.name, len(items), "puzzles", flush=True)
            made.append(pdf)
        b.close()
    z = out / "BGameWorld-christmas-bundle.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in made:
            if "word-search-book" not in p.name: zf.write(p, p.name)     # the book is sold on its own
    print(z.name)

if __name__ == "__main__":
    main(sys.argv[1])
