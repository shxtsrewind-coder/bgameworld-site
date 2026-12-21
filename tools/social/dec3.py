"""Puzzle posts for 25 Dec 2026 - 7 Jan 2027 (p243-p298), plus 14 Pin-only word ladders (p299-p312).

The new look (themes.py): Christmas Night up to 6 January, Bold Pop from 7 January.
Facebook: 4 a day (06, 09, 16, 19 UTC), a word ladder every day, no game twice in a day.
Pinterest: 4 Pins a day, as dec2.py: the day's ladder at 06:00, the best other at 10:00, a Pin-only ladder at 14:00,
the next best other at 18:00.

Puzzles are found by the checks in gamedata.py (one answer each, nothing repeated from earlier posts or from the
extra Pinterest accounts), from Christmas, New Year and winter word lists.

    python3 dec3.py      # check, render, write answer pages + src/posts.json + src/pins.json
"""
import json, re, random, signal, datetime as dt
import gamedata as g
import design as d
import themes
import nov, dec2, pinaccounts as pa
from nov import wordezy, sortezy, scramble, warmezy, ladder, letterezy, search

START = dt.datetime(2026, 12, 25, tzinfo=dt.timezone.utc)
FIRST_ID, EXTRA_ID = 243, 299
NAMES = {"es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese", "it": "Italian"}

class Slow(Exception): pass
def _alarm(*_): raise Slow()
signal.signal(signal.SIGALRM, _alarm)
def tryit(f, *a, secs=8, **k):
    """Runs a puzzle check; None if it fails or takes too long (some word searches never settle)."""
    signal.alarm(secs)
    try: return f(*a, **k)
    except (Slow, AssertionError, ValueError, TypeError, StopIteration, KeyError, IndexError): return None
    finally: signal.alarm(0)

# ------------------------------------------------------------------ what's been used already
def _old_titles():
    import html, pathlib
    return {html.unescape(re.sub(r"<.*?>", "", m)).upper() for f in pathlib.Path(nov.SITE / "a").glob("p*/index.html")
            if int(f.parent.name[1:]) < FIRST_ID for m in re.findall(r"<h2[^>]*>(.*?)</h2>", f.read_text())}
OLD = _old_titles()
USED_PAIRS = {frozenset(x) for x in pa.LADDERS} | {frozenset((a, b)) for a, b, _ in dec2.EXTRA}

# ------------------------------------------------------------------ word ladders
LADDER_CANDIDATES = [
    ("gift", "wrap", "Boxing Day leftovers: one last present to wrap."),
    ("tree", "star", "Top of the tree. How fast can you get there?"), ("bell", "ring", "Ring in the new year. What's your route?"),
    ("cold", "warm", "Warm up by the fire. What's your route?"), ("sled", "hill", "Snow day! What's your route?"),
    ("date", "time", "The countdown's on. How fast can you do it?"), ("song", "tune", "Auld Lang Syne. What's your route?"),
    ("boot", "shoe", "Kick off the snow boots. What's your route?"), ("coal", "fire", "Keep the fire going. What's your route?"),
    ("dawn", "dusk", "The shortest days of the year. What's your route?"), ("rain", "snow", "Will it snow? How fast can you get there?"),
    ("moon", "star", "A clear winter night. What's your route?"), ("door", "bell", "Who's at the door? What's your route?"),
    ("sock", "shoe", "Getting ready to go out. What's your route?"), ("soup", "bowl", "Something warm for lunch. What's your route?"),
    ("mugs", "cups", "Hot cocoa for everyone. What's your route?"), ("list", "done", "New year, new to-do list. Can you finish it?"),
    ("plan", "goal", "New year goals. What's your route?"), ("lazy", "busy", "Back to work soon. What's your route?"),
    ("gold", "glow", "Golden lights. How fast can you get there?"), ("lamp", "glow", "Cosy evenings in. What's your route?"),
    ("game", "play", "Family game night. What's your route?"), ("cake", "tart", "Dessert time. What's your route?"),
    ("hugs", "kiss", "Midnight on New Year's Eve. What's your route?"), ("east", "west", "Travelling home after the holidays. What's your route?"),
    ("hail", "snow", "Wild winter weather. What's your route?"), ("wool", "silk", "Cosy scarves. What's your route?"),
    ("year", "next", "On to next year. How fast can you do it?"), ("rest", "work", "Back to work. What's your route?"),
    ("dark", "lite", "Lights on. What's your route?"), ("fish", "dish", "Christmas Eve dinner. Quick one."),
    ("ball", "drop", "The ball drops at midnight. What's your route?"), ("wish", "come", "Make a wish. What's your route?"),
    ("cold", "heat", "Turn the heating up. What's your route?"), ("pine", "tree", "A real tree this year? What's your route?"),
    ("mint", "tea", None), ("deer", "herd", "Reindeer on the move. What's your route?"), ("nuts", "pies", "Holiday baking. What's your route?"),
    ("blue", "gray", "Grey winter skies. What's your route?"), ("toys", "joys", "Joy to the world. Quick one."),
    ("walk", "park", "A New Year's Day walk. What's your route?"), ("chef", "cook", "Who's cooking tonight? What's your route?"),
    ("feet", "warm", "Warm feet, happy holidays. What's your route?"), ("best", "wish", "Best wishes for the new year. What's your route?"),
    ("glad", "bold", "New year, bold plans. What's your route?"), ("calm", "rest", "A slow day in. What's your route?"),
    ("frog", "pond", "A frozen pond. What's your route?"), ("hand", "mitt", "Mittens on. What's your route?"),
    ("warm", "wool", "Knit something cosy. What's your route?"), ("logs", "burn", "Logs on the fire. What's your route?"),
    ("bake", "buns", "Holiday baking. What's your route?"), ("wolf", "pack", "Howling at the winter moon. What's your route?"),
    ("deer", "park", "A frosty walk in the deer park. What's your route?"), ("mice", "hole", "Not a creature was stirring, not even a mouse. Only 3 moves."),
    ("cold", "wind", "Wrap up warm. What's your route?"), ("good", "luck", "Good luck for the new year! What's your route?"),
    ("kind", "word", "A kind word goes a long way. What's your route?"), ("gift", "card", "The last-minute present. What's your route?"),
    ("shop", "till", "Shop till you drop at the sales. What's your route?"), ("bags", "full", "Bags full from the January sales. What's your route?"),
    ("full", "moon", "A full moon over the snow. What's your route?"), ("moon", "beam", "Moonlight on the snow. What's your route?"),
    ("ball", "gown", "Dressing up for the New Year's party. What's your route?"), ("hats", "coat", "Hat and coat on, it's cold out. What's your route?"),
    ("song", "bird", "A winter robin sings. What's your route?"), ("horn", "band", "Strike up the band. What's your route?"),
    ("lake", "pond", "A frozen lake. What's your route?"),
]
def find_ladders(need):
    out, seen = [], set()
    for a, b, q in LADDER_CANDIDATES:
        if not q or frozenset((a, b)) in USED_PAIRS or frozenset((a, b)) in seen: continue
        p = tryit(ladder, a, b, q)
        if not p: continue
        n = int(re.search(r"Par is (\d+)", p["sub"]).group(1))
        if not 3 <= n <= 6 or p["ans_title"].upper() in OLD: continue
        seen.add(frozenset((a, b))); out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} ladders")

# ------------------------------------------------------------------ Wordezy: one letter missing, explained from the colours
WZ_ANSWERS = ["frost", "toast", "party", "sweet", "cocoa", "scarf", "skate", "chill", "flake", "light", "happy", "clock",
              "fresh", "merry", "snowy", "dream", "start", "boots", "games", "cheer", "jolly", "gifts", "carol", "noise"]
COLOR = {"g": "green", "y": "gold", "x": "grey"}
def wz_why(ans, guesses, listed):
    out = []
    for w in listed:
        if w == ans: continue
        for gs in guesses:
            ca, cw = g.wordle_colors(gs, ans), g.wordle_colors(gs, w)
            if ca != cw:
                i = next(k for k in range(5) if ca[k] != cw[k])
                out.append(f"{w.upper()} would turn the {gs[i].upper()} in {gs.upper()} {COLOR[cw[i]]}, not {COLOR[ca[i]]}.")
                break
    return " ".join(out) + f" That leaves {ans.upper()}."
def find_wordezy(need, seed):
    out = []
    for ans in WZ_ANSWERS:
        if ans not in g.WZ_DICT or f"THE ANSWER WAS {ans.upper()}" in OLD: continue
        res = tryit(g.wz_find, ans, 1, 1500, seed, secs=25)
        if not res: continue
        _, typed, gs, cs, pm = res[0]
        wrong = sorted((w for w in pm if w != ans), key=g.freq)[:3]
        if len(wrong) < 2: continue
        listed = wrong + [ans]
        p = wordezy(ans, gs, typed, listed, wz_why(ans, gs, listed))
        out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} wordezy")

# ------------------------------------------------------------------ Scramble
SCR_WORDS = [("turkey", "the star of many Christmas dinners."), ("scarf", "wrap it round your neck."),
             ("glitter", "sparkly, and it gets everywhere."), ("family", "who you spend the holidays with."),
             ("freeze", "what puddles do on a cold night."), ("journal", "write the new year in it."),
             ("cookie", "a sweet treat from the oven."), ("movie", "a cosy night in with popcorn.")]
def find_scrambles(need):
    out = []
    for i, (w, hint) in enumerate(SCR_WORDS):
        if f"THE WORD WAS {w.upper()}" in OLD: continue
        p = None
        for seed in range(60 + i * 7, 60 + i * 7 + 5):
            p = tryit(scramble, w, seed, hint, headline="8 letters. One word." if len(w) == 8 else None)
            if p: break
        if p: out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} scrambles")

# ------------------------------------------------------------------ Word search: a straight line, decoys made of its own pieces
SEARCH = [("SNOWFLAKE", ["COLD", "FROST", "WHITE", "ICE", "FLURRY", "SLEET", "WIND", "HAIL"]),
          ("CONFETTI", ["PARTY", "CHEER", "TOAST", "CLOCK", "BELLS", "MUSIC", "DANCE", "HATS"]),
          ("FIREWORKS", ["BANG", "SPARK", "BOOM", "LIGHT", "NIGHT", "SKY", "COLOR", "FLASH"]),
          ("SNOWBALL", ["THROW", "DUCK", "COLD", "PACK", "AIM", "FORT", "SNOW", "MITT"]),
          ("CALENDAR", ["MONTH", "WEEK", "DATE", "YEAR", "DAYS", "PLAN", "NOTE", "PAGE"]),
          ("BLIZZARD", ["STORM", "GUST", "DRIFT", "COLD", "WHITE", "WIND", "ICE", "SNOW"]),
          ("RESOLUTION", ["GOAL", "PLAN", "HABIT", "START", "FRESH", "HOPE", "WISH", "LIST"]),
          ("SLEDGING", ["HILL", "SNOW", "RACE", "FAST", "SLIDE", "WHEE", "COLD", "FUN"]),
          ("PENGUINS", ["ICE", "FISH", "SLIDE", "WADDLE", "COLD", "SNOW", "SWIM", "EGG"]),
          ("FIREPLACE", ["LOGS", "WARM", "GLOW", "ASH", "HEAT", "COSY", "SPARK", "CHAIR"]),
          ("SNOWDRIFT", ["DEEP", "PILE", "WIND", "COLD", "WHITE", "BANK", "SHOVEL", "BOOTS"])]
DIRS = [(0, 1), (1, 0), (1, 1), (0, -1), (-1, 0), (-1, -1), (1, -1), (-1, 1)]
def search_auto(word, others, seed):
    n = len(word); rnd = random.Random(seed)
    for _ in range(500):
        dr, dc = rnd.choice(DIRS); r0, c0 = rnd.randrange(g.NWS), rnd.randrange(g.NWS)
        cells = [(r0 + dr * i, c0 + dc * i) for i in range(n)]
        if all(0 <= r < g.NWS and 0 <= c < g.NWS for r, c in cells): break
    a, b = word[:n - 2], word[:n - 3]
    decoys = [(a, rnd.choice(DIRS)), (b, rnd.choice(DIRS)), (word[2:], rnd.choice(DIRS))]
    return search(word, cells, [o for o in others if word not in o and o not in word][:8], decoys, seed, f"The {a} and {b} near-misses are decoys.")
def find_searches(need):
    out = []
    for i, (w, others) in enumerate(SEARCH):
        if f"HERE'S {w}" in OLD: continue
        p = None
        for seed in range(700 + 11 * i, 700 + 11 * i + 6):
            p = tryit(search_auto, w, others, seed, secs=6)
            if p: break
        if p: out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} searches")

# ------------------------------------------------------------------ Warmezy: rows picked from the game's own rankings
WARM = [("sweater", "A cosy secret word", "Pull it over your head. "), ("sleigh", "A festive secret word", "Dashing through the snow. "),
        ("fireworks", "A sparkly secret word", "Look up at midnight. "), ("countdown", "A New Year's secret word", "Ten, nine, eight... "),
        ("snowstorm", "A wintry secret word", "Stay indoors tonight. "), ("confetti", "A party secret word", "Throw it in the air. ")]
# Each secret word's closest words in Warmezy were read before picking it: cocoa (commodities), sledge (hammers)
# and resolution (the UN kind) were dropped because their neighbours don't match the season.
def warm_auto(secret, headline, flavour):
    o = g.warm_options(secret)
    top = [w for w, _ in o["top"] if w != secret and secret not in w and w not in secret]
    hot = [w for w, _ in o["hot"] if secret not in w]
    guesses = top[2:4] + hot[:3] + ["number"]
    picks = [w for w in top if w not in guesses][:4]
    assert len(guesses) == 6 and len(picks) == 4
    return warmezy(secret, guesses, picks, headline, flavour)
def find_warm(need):
    out = []
    for s, h, f in WARM:
        if f"THE SECRET WORD WAS {s.upper()}" in OLD or s not in g.IDX: continue
        p = tryit(warm_auto, s, h, f, secs=30)
        if p: out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} warmezy")

# ------------------------------------------------------------------ Letterezy
LET = [("toasted", "marshmallows by the fire, done just right."), ("snowing", "look outside: it's ___!"),
       ("goodbye", "say it to the old year tonight."), ("morning", "the start of a brand-new day."),
       ("weekend", "Saturday and Sunday."), ("pancake", "flip it in the pan."), ("dancing", "what everyone's doing at the party.")]
def find_letters(need):
    out = []
    for i, (w, hint) in enumerate(LET):
        if f"THE WORD WAS {w.upper()}" in OLD or w not in g.LET_VALID: continue
        ex = tryit(g.letter_extras, w, secs=30)
        if not ex: continue
        p = tryit(letterezy, w, ex[len(ex) // 2], 80 + i, hint)
        if p: out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} letterezy")

# ------------------------------------------------------------------ Lingoezy: false friends not yet used anywhere (the extra accounts took the first 36)
SKIP_LINGO = {"constipated"}          # a fine false friend, but not for a family puzzle feed
def find_lingo(need):
    out = []
    for k, (lang, en, ans, trap, trap_en) in enumerate(pa.lingo_free()[36:]):
        if en.lower() in SKIP_LINGO: continue
        q = tryit(pa.lingo_pin, lang, en, ans, trap, trap_en, 1300 + k)
        if not q: continue
        p = nov.lingo(lang, en, q["options"], f"“{en[0].upper() + en[1:]}” in {NAMES[lang]}?", f"One of these means {trap_en}.",
                      f"How do you say \"{en}\" in {NAMES[lang]}? The obvious answer means {trap_en}, which is something else entirely.")
        if p["ans_title"].upper() in OLD: continue
        out.append(p)
        if len(out) == need: return out
    raise SystemExit(f"only {len(out)} lingo")

def find_sort(need):
    import dec
    old = set()
    for mod in (nov, dec, dec2):
        for t in re.findall(r'sortezy\("([A-D ]+)"', open(mod.__file__).read()): old.add(tuple(t.split()))
    tubes = g.sort_find(12, need, 5000, exclude=old)
    return [sortezy(t, 12, sub="Pour onto the same colour or an empty tube.") for t in tubes]

def find_link(need):
    segs = [g.link_find(k, 3000 + 97 * i) for i, k in enumerate([5, 6][:need])]
    caps = ["Join each pair of matching dots without crossing lines, and fill every square. There's only one way to do it.",
            "Six pairs this time. Join each pair without crossing lines and fill every square. Only one way works."]
    return [nov.linkezy(i, caps[i], segs) for i in range(need)]

# ------------------------------------------------------------------ the fortnight
PLAN = [  # the three games besides the day's word ladder
    ("wordezy", "scramble", "search"), ("warmezy", "letterezy", "lingoezy"), ("wordezy", "search", "sortezy"),
    ("scramble", "warmezy", "letterezy"), ("wordezy", "lingoezy", "linkezy"), ("search", "scramble", "warmezy"),
    ("wordezy", "letterezy", "lingoezy"), ("scramble", "search", "warmezy"), ("wordezy", "letterezy", "sortezy"),
    ("scramble", "lingoezy", "search"), ("wordezy", "warmezy", "letterezy"), ("scramble", "search", "linkezy"),
    ("wordezy", "warmezy", "lingoezy"), ("wordezy", "scramble", "letterezy")]

def build():
    count = {}
    for day in PLAN:
        for k in day: count[k] = count.get(k, 0) + 1
    pools = {"wordezy": find_wordezy(count["wordezy"], 7), "scramble": find_scrambles(count["scramble"]),
             "search": find_searches(count["search"]), "warmezy": find_warm(count["warmezy"]),
             "letterezy": find_letters(count["letterezy"]), "lingoezy": find_lingo(count["lingoezy"]),
             "sortezy": find_sort(count["sortezy"]), "linkezy": find_link(count["linkezy"])}
    lads = find_ladders(28)
    P = []
    for day, games in enumerate(PLAN):
        a, b, c = (pools[k].pop(0) for k in games)
        for slot, p in enumerate([a, lads[day], b, c]):
            p["id"] = f"p{FIRST_ID + len(P):03d}"
            p["at"] = (START + dt.timedelta(days=day, hours=(6, 9, 16, 19)[slot])).strftime("%Y-%m-%dT%H:%M:%SZ")
            p["theme"] = themes.theme_for(p["at"])
            if p["theme"] == "pop" and p["game"] == "ladder": p["zoom"] = 0.9     # room for Bold Pop's card frame
            P.append(p)
    X = []
    for i, p in enumerate(lads[14:]):
        p["id"] = f"p{EXTRA_ID + i:03d}"
        p["at"] = (START + dt.timedelta(days=i, hours=14)).strftime("%Y-%m-%dT%H:%M:%SZ")   # its Pin time; no Facebook post
        p["theme"] = themes.theme_for(p["at"])
        if p["theme"] == "pop": p["zoom"] = 0.9
        X.append(p)
    return P, X

def pin_plan(P, X):
    out = []
    for day in range(14):
        ps = P[4 * day: 4 * day + 4]; base = START + dt.timedelta(days=day)
        at = lambda h: (base + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        lad = next(p for p in ps if p["game"] == "ladder")
        best = sorted((p for p in ps if p["game"] != "ladder"), key=lambda p: dec2.PIN_RANK.index(p["game"]))[:2]
        out += [(lad, at(6)), (best[0], at(10)), (X[day], at(14)), (best[1], at(18))]
    return out

def check(P, X):
    import collections
    words = [p for p in P + X if p["game"] not in ("sortezy", "linkezy")]
    for p in words: assert p["ans_title"].upper() not in OLD, (p["id"], p["ans_title"])
    days = collections.defaultdict(list)
    for p in P: days[p["at"][:10]].append(p["game"])
    assert all(len(v) == 4 and len(set(v)) == 4 and "ladder" in v for v in days.values()), days
    assert len(P) == 56 and len(X) == 14 and len({p["ans_title"] for p in words}) == len(words)
    assert len({p["vis"] for p in P + X}) == 70

if __name__ == "__main__":
    P, X = build(); check(P, X)
    dec2.pin_plan = pin_plan            # dec2.publish writes the Pins with this
    dec2.publish(P, X)
    json.dump([{k: p[k] for k in ("id", "game", "at", "theme", "headline", "ans_title")} for p in P + X],
              open(nov.HERE / "data" / "dec3.json", "w"), indent=1)
