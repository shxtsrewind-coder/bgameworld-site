"""Paid Christmas puzzle packs for the BGameWorld shop (sold on Gumroad).

    python3 shop_packs.py OUT_DIR      # writes the PDFs and a bundle zip to OUT_DIR

Never write the PDFs inside this repo: it is public, and the site serves its files.

Each pack: cover, "inside this pack" page (contents, printing, licence), the puzzles, then the
answers four to a page. US Letter, also prints on A4 with "fit to page". Puzzles are built with
the same generators and checks as the free printables (printables.py).
"""
import sys, json, random, zipfile, itertools, pathlib, tempfile, shutil, functools
from playwright.sync_api import sync_playwright
import gamedata as g, design as d, printables as pr, shop_words as W

E = d.e
SITE = d.SITE
PICS = pathlib.Path("/home/claude/design-xmas/pics")   # the drawn Christmas pictures (covers)
COLORS = ["#C8102E", "#1E7B4F", "#2F6FD1", "#9A5B2E", "#6B3FA0", "#B7410E"]

PACKS = [
    dict(slug="christmas-puzzle-pack", title="Christmas Puzzle Pack", price="$5", pic="bauble-branches",
         sub="30 Christmas puzzles for grown-ups: word searches, word scrambles and word ladders",
         chips=["30 puzzles", "Answer keys", "Print at home"]),
    dict(slug="large-print-christmas-word-search", title="Large Print Christmas Word Search", price="$7", pic="snowy-cabin",
         sub="50 Christmas word searches with big, clear letters, easy on the eyes",
         chips=["50 puzzles", "Large print", "Answer keys"]),
    dict(slug="kids-christmas-activity-pack", title="Kids Christmas Activity Pack", price="$4", pic="snowman-day",
         sub="25 Christmas puzzles for ages 6 to 10: word searches and word scrambles",
         chips=["25 puzzles", "Ages 6 to 10", "Answer keys"]),
    dict(slug="christmas-word-ladders", title="Christmas Word Ladders", price="$3", pic="christmas-village",
         sub="24 Christmas word ladders, from easy to tricky. Change one letter at a time",
         chips=["24 ladders", "Easy to tricky", "Answer keys"]),
]

# ------------------------------------------------------------------ word lists -> puzzle specs
def pick_search(words, level, need):
    n = pr.LEVEL[level][0]; out = []
    for raw in words.split():
        w = raw.replace("_", "")
        if len(w) > n or len(w) < (3 if level == "kids" else 4): continue
        if any(w in x.replace("_", "") or w[::-1] in x.replace("_", "") or x.replace("_", "") in w or x.replace("_", "")[::-1] in w for x in out): continue
        out.append(raw)
        if len(out) == need: break
    assert len(out) == need, (words, level, out)
    return " ".join(out)

def pick_scramble(words, need):
    out = []
    for w in words.split():
        if pr.anagrams(w): continue
        try: g.derange(w, 1)
        except Exception: continue
        out.append(w)
        if len(out) == need: break
    assert len(out) == need, (words, out)
    return " ".join(out)

@functools.lru_cache(None)
def ladder_sets(seed=2026):
    """18 ladders at each length (3, 4, 5 and 6 moves); no end word used more than twice."""
    cache = pathlib.Path(tempfile.gettempdir()) / f"bgw-shop-ladders-{seed}.json"
    if cache.exists(): return {int(k): v for k, v in json.loads(cache.read_text()).items()}
    by = _ladder_sets(seed); cache.write_text(json.dumps(by)); return by

def _ladder_sets(seed):
    words = [w for w in dict.fromkeys(W.LADDER_WORDS) if len(w) == 4 and w.lower() in g.CORE4]
    pairs = []
    for a, b in itertools.combinations(words, 2):
        p = g.ladder_path(a.lower(), b.lower())
        if p and 3 <= len(p) - 1 <= 6:
            try: g.ladder_ok(p)
            except AssertionError: continue
            pairs.append((a, b, len(p) - 1))
    rnd = random.Random(seed); rnd.shuffle(pairs)
    used, by = {}, {3: [], 4: [], 5: [], 6: []}
    for a, b, m in pairs:
        if len(by[m]) >= 18 or used.get(a, 0) >= 2 or used.get(b, 0) >= 2: continue
        by[m].append(f"{a}-{b}"); used[a] = used.get(a, 0) + 1; used[b] = used.get(b, 0) + 1
    assert all(len(v) == 18 for v in by.values()), {k: len(v) for k, v in by.items()}
    return by

def no_repeats(page):
    ends = [w for x in page for w in x.split("-")]
    return len(ends) == len(set(ends))

def ladder_pages(which):
    by = ladder_sets()
    own, rest = {}, {}                                   # the Word Ladders pack takes 6 of each length, no word twice on a page
    for m in (3, 4, 5, 6):
        own[m] = []
        for x in by[m]:
            if len(own[m]) < 6 and no_repeats(own[m] + [x]): own[m].append(x)
        rest[m] = [x for x in by[m] if x not in own[m]]
        assert len(own[m]) == 6 and len(rest[m]) == 12, m
    if which == "ladders":                               # one page per difficulty, easy to trickiest
        pages = [own[m] for m in (3, 4, 5, 6)]
    else:                                                # 8 mixed pages, each easy to harder
        rnd = random.Random(7)
        for _ in range(2000):
            pools = {m: rnd.sample(rest[m], 12) for m in (3, 4, 5, 6)}
            seq = [pools[m][i] for i in range(12) for m in (3, 4, 5, 6)]
            pages = [seq[i * 6:(i + 1) * 6] for i in range(8)]
            if all(no_repeats(p) for p in pages): break
        else: raise RuntimeError("couldn't spread the ladders")
    for p in pages: assert no_repeats(p), p
    return [sorted(p, key=lambda x: len(g.ladder_path(*x.lower().split("-")))) for p in pages]

def mix(*groups):
    """Spread the kinds evenly through the pack: search, scramble, search, ladder, ..."""
    tagged = [((i + 0.5) / len(grp), k, x) for k, grp in enumerate(groups) for i, x in enumerate(grp)]
    return [x for _, _, x in sorted(tagged, key=lambda t: (t[0], t[1]))]

def specs(pack):
    s, k = pack["slug"], 0
    def col():
        nonlocal k; k += 1; return COLORS[(k - 1) % len(COLORS)]
    if s == "christmas-puzzle-pack":
        srch = [dict(kind="search", level="adult", title=f"{t} Word Search", theme=t, find="words", color=col(), words=pick_search(w, "adult", 16)) for t, w in W.ADULT_SEARCH]
        scr = [dict(kind="scramble", level="adult", title=f"Christmas Scramble: {t[0].upper() + t[1:]}", theme=t, color=col(), words=pick_scramble(w, 12)) for t, w in W.ADULT_SCRAMBLE]
        lad = [dict(kind="ladder", level="adult", title=f"Christmas Word Ladders {i + 1}", theme="Christmas", color=col(), words=" ".join(pg)) for i, pg in enumerate(ladder_pages("pack"))]
        return mix(srch, scr, lad)
    if s == "large-print-christmas-word-search":
        return [dict(kind="search", level="large", title=f"{t} Word Search", theme=t, find="words", color=col(), words=pick_search(w, "large", 12)) for t, w in W.LARGE]
    if s == "kids-christmas-activity-pack":
        srch = [dict(kind="search", level="kids", title=f"{t} Word Search", theme=t, find="words", color=col(), words=pick_search(w, "kids", 10)) for t, w in W.KIDS_SEARCH]
        scr = [dict(kind="scramble", level="kids", title=f"Scramble: {t[0].upper() + t[1:]}", theme=t, color=col(), words=pick_scramble(w, 10)) for t, w in W.KIDS_SCRAMBLE]
        return mix(srch, scr)
    names = ["Easy", "Getting warmer", "Tricky", "Trickiest"]
    return [dict(kind="ladder", level="adult", title=f"Christmas Word Ladders: {names[i]}", theme="Christmas", color=col(), words=" ".join(pg)) for i, pg in enumerate(ladder_pages("ladders"))]

# ------------------------------------------------------------------ pages
CUR = {}
def foot(p, page):
    if page != 1: return ""
    return (f'<div class="foot"><div><b>{E(CUR["title"])}</b> &middot; {CUR.get("unit", "Puzzle")} {p["n"]} of {CUR["count"]}<br>'
            f'&copy; 2026 BGameWorld &middot; For personal and classroom use</div><div>Answers at the back<br><b>bgameworld.com</b></div></div>')
pr.foot = foot

PACK_CSS = """
.cover{width:8.5in;height:11in;position:relative;overflow:hidden;background:#0B1534;color:#fff;page-break-after:always;font-family:"Libre Franklin",sans-serif}
.cover img.pic{width:8.5in;height:5.67in;object-fit:cover;display:block}
.cover .fade{position:absolute;left:0;right:0;top:4.6in;height:1.1in;background:linear-gradient(rgba(11,21,52,0),#0B1534)}
.cover .body{padding:.25in .7in 0}
.cover .brand{display:flex;align-items:center;gap:10px;font:700 20px/1 "Zilla Slab"}
.cover .brand img{width:96px;background:#fff;border-radius:8px;padding:4px 8px}
.cover h1{font:700 58px/1.02 "Zilla Slab",serif;margin:18px 0 12px;letter-spacing:-.01em}
.cover p{font:500 20px/1.4 "Libre Franklin";color:#D5DCEE;margin:0 0 22px;max-width:6.4in}
.cover .chips{display:flex;gap:10px;flex-wrap:wrap}
.cover .chips span{border:2px solid #F2C14E;color:#F2C14E;border-radius:999px;padding:8px 16px;font:700 16px/1 "Libre Franklin"}
.cover .lights{position:absolute;left:0;right:0;top:5.62in;height:22px;background-image:radial-gradient(circle at 14px 10px,#FF4D5E 5px,transparent 6px),radial-gradient(circle at 42px 13px,#FFD45C 5px,transparent 6px),radial-gradient(circle at 70px 10px,#4BD68B 5px,transparent 6px),radial-gradient(circle at 98px 13px,#5CB8FF 5px,transparent 6px);background-size:112px 22px;background-repeat:repeat-x}
.cover .cfoot{position:absolute;left:.7in;right:.7in;bottom:.45in;border-top:1px solid #2A3A6B;padding-top:10px;display:flex;justify-content:space-between;font:500 13px/1.4 "Libre Franklin";color:#A9B6D6}
.inside{width:8.5in;height:11in;padding:.6in .7in;position:relative;page-break-after:always;color:#121212;font-family:"Libre Franklin",sans-serif}
.inside h2{font:700 34px/1.05 "Zilla Slab";margin:0 0 6px}.inside h3{font:700 19px/1.2 "Zilla Slab";margin:22px 0 6px}
.inside p,.inside li{font:400 14.5px/1.5 "Libre Franklin";color:#333;margin:0 0 8px}
.toc{columns:2;column-gap:28px;margin:12px 0 0;padding:0;list-style:none}
.toc li{display:flex;gap:8px;break-inside:avoid;font-size:13px;margin:0 0 3px;border-bottom:1px dotted #c9c9c4}
.toc li b{width:24px;color:#C8102E}.toc li span{flex:1}
.divider{width:8.5in;height:11in;display:flex;flex-direction:column;align-items:center;justify-content:center;page-break-after:always;font-family:"Libre Franklin";color:#121212}
.divider h2{font:700 60px/1 "Zilla Slab";margin:0 0 10px}.divider p{font:500 18px/1.4 "Libre Franklin";color:#4A4A4A}
.keys{width:8.5in;height:11in;display:grid;grid-template-columns:4.25in 4.25in;grid-template-rows:5.5in 5.5in;page-break-after:always;position:relative}
.keys .kc{width:4.25in;height:5.5in;overflow:hidden;position:relative;border-right:1px dashed #DCDCD7;border-bottom:1px dashed #DCDCD7}
.keys .kc>.sheet{transform:scale(.5);transform-origin:0 0;page-break-after:auto}
.keys .kc .num{position:absolute;left:.3in;top:.12in;font:700 13px/1 "Libre Franklin";color:#6B6B6B;z-index:2}
"""

def cover(pack, count_line):
    return (f'<div class="cover"><img class="pic" src="file://{PICS / (pack["pic"] + ".png")}"><div class="fade"></div><div class="lights"></div>'
            f'<div class="body"><div class="brand"><img src="file://{SITE}/logo.webp" alt=""></div>'
            f'<h1>{E(pack["title"])}</h1><p>{E(pack["sub"])}</p>'
            f'<div class="chips">{"".join(f"<span>{E(c)}</span>" for c in pack["chips"])}</div></div>'
            f'<div class="cfoot"><span>&copy; 2026 BGameWorld &middot; bgameworld.com</span><span>US Letter &middot; prints on A4 with "fit to page"</span></div></div>')

def inside(pack, items):
    toc = "".join(f'<li><b>{p["n"]}</b><span>{E(p["title"])}</span></li>' for p in items)
    return (f'<div class="inside"><h2>Inside this pack</h2><p>{E(pack["sub"])}. Answers are at the back, four to a page.</p>'
            f'<ul class="toc">{toc}</ul>'
            f'<h3>Printing</h3><p>Print at 100% on US Letter paper. On A4, choose "Fit to page". Black and white works fine; colour adds the festive touches.</p>'
            f'<h3>You may</h3><p>Print as many copies as you need for your own home or your own classroom, this year and every year.</p>'
            f'<h3>Please don\'t</h3><p>Share, upload, sell or give away the PDF file itself. Thank you for supporting a small puzzle maker.</p>'
            f'<h3>More puzzles</h3><p>New free puzzles every day at <b>bgameworld.com</b>: word searches, word ladders, scrambles and more.</p></div>')

def build_pack(pack, out_dir, browser):
    items = specs(pack)
    CUR.update(title=pack["title"], count=len(items), unit="Sheet" if pack["slug"] == "christmas-word-ladders" else "Puzzle")
    puzzles, answers = [], []
    for i, p in enumerate(items, 1):
        p["n"] = i
        p.setdefault("find", f'{p["theme"]} words')
        front, back = pr.build(p, 7000 + i * 31 + len(pack["slug"]))
        puzzles.append(front); answers.append((i, back))
    keys = ""
    for j in range(0, len(answers), 4):
        cells = "".join(f'<div class="kc"><span class="num">{n}</span>{html}</div>' for n, html in answers[j:j + 4])
        keys += f'<div class="keys">{cells}</div>'
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{pr.SHEET_CSS}{PACK_CSS}</style></head><body>'
           f'{cover(pack, len(items))}{inside(pack, items)}{"".join(puzzles)}'
           f'<div class="divider"><h2>Answers</h2><p>{E(pack["title"])}</p></div>{keys}</body></html>')
    tmp = pathlib.Path(tempfile.mkdtemp()) / "pack.html"; tmp.write_text(doc)
    page = browser.new_page(); page.goto(f"file://{tmp}"); page.wait_for_timeout(400)
    pdf = out_dir / f'BGameWorld-{pack["slug"]}.pdf'
    page.pdf(path=str(pdf), width="8.5in", height="11in", print_background=True, margin=dict(top="0", right="0", bottom="0", left="0"))
    page.close()
    return pdf, items

def main(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    assert SITE not in out.resolve().parents, "keep paid PDFs out of the public repo"
    made = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        only = sys.argv[2:]                             # optional: rebuild just these pack slugs
        for pack in PACKS:
            if only and pack["slug"] not in only:
                made.append(out / f'BGameWorld-{pack["slug"]}.pdf'); continue
            pdf, items = build_pack(pack, out, b)
            made.append(pdf); print(pdf.name, len(items), "puzzles")
        b.close()
    z = out / "BGameWorld-christmas-bundle.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in made: zf.write(p, p.name)
    print(z.name)

if __name__ == "__main__":
    main(sys.argv[1])
