"""Puzzle posts for 11-24 December 2026 (p173-p228), plus 14 Pin-only word ladders (p229-p242).

Facebook: 4 a day as before (06, 09, 16, 19 UTC, around the 12:00 challenge post), every game, a word ladder every day.
Pinterest: 4 Pins a day, chosen by what people tap. In the two weeks to 8 Dec, word ladder Pins brought 2,596
people, Wordezy 174, Scramble 127, Warmezy 85, Word Search 64, Letterezy 10, and Lingoezy, Sortezy and Linkezy
none. So each day pins two ladders (the day's Facebook one and a Pin-only one) and the day's two best others:
    06:00 the day's ladder · 10:00 best other · 14:00 Pin-only ladder · 18:00 next best other

    python3 dec2.py           # check every puzzle, render images, write answer pages + src/posts.json + src/pins.json
"""
import json, datetime as dt
import gamedata as g
import design as d
import nov
from nov import wordezy, lingo, sortezy, scramble, warmezy, ladder, letterezy, search

LINKS = json.load(open(nov.HERE / "data" / "links-dec2.json"))
def linkezy(i, cap): return nov.linkezy(i, cap, LINKS)

def build_puzzles():
    P = [
     # ---------------- Fri 11 Dec
     wordezy("fudge", ["begun", "often", "refer"], "?udge", ["budge", "judge", "nudge", "fudge"],
             "F turned gold in OFTEN and REFER, so the word has an F. Budge, judge and nudge don't, which leaves FUDGE."),
     ladder("wool", "coat", "Bundle up. It's cold out there."),
     scramble("eggnog", 43, "a creamy holiday drink."),
     lingo("es", "exit", ["éxito", "salida", "escuela", "estrella"], "“Exit” in Spanish?", "One of these means success.",
           "How do you say \"exit\" in Spanish? The obvious answer would be a big success, just not a way out."),
     # ---------------- Sat 12
     warmezy("mittens", ["gloves", "socks", "hats", "coats", "hat", "number"], ["parkas", "knitted", "booties", "slippers"],
             "A cosy secret word", "Keep your hands warm. "),
     ladder("east", "wind", "A cold east wind is blowing. What's your route?"),
     search("CANDYCANE", [(1 + i, 9) for i in range(9)], ["MINT", "STRIPES", "SUGAR", "LOLLIPOP", "FUDGE", "TOFFEE", "GUMDROP", "COCOA"],
            [("CANDYC", (0, 1)), ("CAND", (1, 1)), ("CANE", (1, 0))], 65, "The CANDYC and CAND near-misses are decoys."),
     letterezy("garland", "ab", 33, "drape it on the tree or over the fireplace."),
     # ---------------- Sun 13
     wordezy("carol", ["learn", "after", "black"], "caro?", ["carob", "carom", "carol"],
             "L turned gold in LEARN and BLACK, so the word has an L. Carob and carom don't, which leaves CAROL.", sub="Carob, carom or carol?"),
     sortezy("CBDC BBAA DCDC DBAA".split(), 11),
     ladder("mint", "cake", "Something sweet. How fast can you get there?"),
     scramble("festive", 45, "full of holiday cheer."),
     # ---------------- Mon 14
     search("STOCKINGS", [(9, 9 - i) for i in range(9)], ["CANDY", "SOCKS", "TOYS", "GIFTS", "TREATS", "ORANGE", "CHIMNEY", "FIRE"],
            [("STOCK", (1, 0)), ("STOC", (1, 1)), ("KINGS", (0, 1))], 67, "The STOCK and STOC near-misses are decoys."),
     ladder("card", "send", "Christmas cards to write. What's your route?"),
     warmezy("nutcracker", ["ballet", "fairy", "swan", "doll", "theater", "number"], ["cinderella", "pantomime", "suite", "ballets"],
             "A festive secret word", "Think of a night at the theatre. "),
     linkezy(0, "Join each pair of matching dots without crossing lines, and fill every square. There's only one way to do it. Can you find it?"),
     # ---------------- Tue 15
     wordezy("cheer", ["group", "beach", "score"], "chee?", ["cheek", "cheep", "cheer"],
             "R turned gold in GROUP and SCORE, so the word has an R. Cheek and cheep don't, which leaves CHEER.", sub="Cheek, cheep or cheer?"),
     lingo("de", "map", ["Mappe", "Markt", "Landkarte", "Maus"], "“Map” in German?", "One of these is where you keep your papers.",
           "How do you say \"map\" in German? Pick the obvious one and you'll be holding a folder, not finding your way."),
     ladder("hope", "wish", "Make a wish. What's your route?"),
     scramble("sparkle", 47, "what the lights on the tree do."),
     # ---------------- Wed 16
     warmezy("chestnut", ["walnut", "pine", "maple", "tree", "sweet", "number"], ["sycamore", "beech", "oak", "chestnuts"],
             "A wintry secret word", "Roasting on an open fire. "),
     letterezy("trumpet", "bg", 34, "a brass instrument for a Christmas fanfare."),
     ladder("fire", "wood", "Keep the fire going. How fast can you do it?"),
     search("EVERGREEN", [(1 + i, 1 + i) for i in range(9)], ["PINE", "FIR", "SPRUCE", "CEDAR", "HOLLY", "IVY", "YEW", "LAUREL"],
            [("EVERG", (0, 1)), ("EVER", (1, 0)), ("GREEN", (0, -1))], 69, "The EVERG and EVER near-misses are decoys."),
     # ---------------- Thu 17
     wordezy("spice", ["press", "civil", "least"], "spi?e", ["spike", "spine", "spite", "spice"],
             "C turned gold in CIVIL, so the word has a C. Spike, spine and spite don't, which leaves SPICE."),
     ladder("bake", "cook", "Holiday baking. What's your route?"),
     sortezy("AABD BCDB CACB ADDC".split(), 12),
     scramble("twinkle", 49, "___, ___, little star."),
     # ---------------- Fri 18
     search("WORKSHOP", [(8 - i, 2) for i in range(8)], ["ELVES", "TOYS", "HAMMER", "PAINT", "WRAP", "BOWS", "SLEIGH", "LIST"],
            [("WORKS", (0, 1)), ("WORK", (1, 1)), ("SHOP", (1, 0))], 71, "The WORKS and WORK near-misses are decoys."),
     ladder("pine", "cone", "Only 3 moves. Can you find them?"),
     lingo("it", "camera", ["camera", "camicia", "macchina fotografica", "carta"], "“Camera” in Italian?", "Careful: one of these is a room.",
           "How do you say \"camera\" in Italian? Ask for the obvious one and you'll be shown to your room. Handy for holiday photos, though."),
     warmezy("sledding", ["skiing", "snowboarding", "hiking", "skating", "snow", "number"], ["snowshoeing", "sleds", "snowmobile", "wintertime"],
             "A snowy secret word", "Grab a hill and hold on. "),
     # ---------------- Sat 19
     wordezy("glove", ["value", "metal", "loved"], "glo?e", ["globe", "glove"],
             "V turned gold in VALUE and LOVED, so the word has a V. Globe doesn't, which leaves GLOVE.", sub="Globe or glove?"),
     ladder("boot", "shoe", "Snow boots off at the door. What's your route?"),
     scramble("wrapped", 51, "how presents arrive under the tree."),
     linkezy(1, "Six pairs this time. Join each pair of matching dots without crossing lines, and fill every square. There's only one way."),
     # ---------------- Sun 20
     warmezy("ribbon", ["purple", "wreath", "pink", "lace", "silver", "number"], ["sash", "satin", "streamers", "ribbons"],
             "Find the secret word", "Every present needs one. "),
     ladder("kiss", "hugs", "Under the mistletoe. What's your route?"),
     search("SNOWDRIFT", [(9 - i, 1 + i) for i in range(9)], ["SHOVEL", "SLEET", "FLURRY", "STORM", "WIND", "COLD", "PLOW", "WHITE"],
            [("SNOWD", (0, 1)), ("SNOW", (1, 0)), ("DRIF", (1, 1))], 73, "The SNOWD and SNOW near-misses are decoys."),
     sortezy("ADBD BDAC ABBC CDAC".split(), 13),
     # ---------------- Mon 21
     wordezy("lodge", ["could", "found", "delay"], "?odge", ["dodge", "lodge"],
             "L turned gold in COULD and DELAY, so the word has an L. Dodge doesn't, which leaves LODGE.", sub="Dodge or lodge?"),
     lingo("pt", "costume", ["costume", "fantasia", "cozinha", "coração"], "“Costume” in Portuguese?", "One of these is just a habit.",
           "How do you say \"costume\" (for a party) in Portuguese? The obvious answer is just a habit."),
     ladder("time", "zone", "Travelling for the holidays? What's your route?"),
     letterezy("toffees", "am", 35, "chewy sweets in shiny wrappers."),
     # ---------------- Tue 22
     scramble("kindness", 53, "the best gift of all.", headline="8 letters. One word."),
     warmezy("skating", ["skate", "rink", "hockey", "dance", "winter", "number"], ["skaters", "gymnastics", "olympic", "ice"],
             "A wintry secret word", "Lace up. "),
     ladder("cold", "cozy", "From the cold to the couch. What's your route?"),
     sortezy("CDCB ABDC BADA CDAB".split(), 14, sub="One of our hardest.", extra="One of our toughest water sorts. "),
     # ---------------- Wed 23
     wordezy("angel", ["place", "henry", "being"], "ang??", ["anger", "angle", "angel"],
             "L and E both turned gold, which rules out anger. In PLACE the E is gold in the last spot, so the word doesn't end in E. That rules out angle and leaves ANGEL.",
             sub="Anger, angle or angel?"),
     letterezy("turkeys", "bg", 36, "the birds on many holiday tables."),
     ladder("gold", "mine", "Strike gold. What's your route?"),
     linkezy(2, "Seven pairs, the biggest size. Join each pair of matching dots without crossing lines, and fill every square."),
     # ---------------- Thu 24 (Christmas Eve)
     search("SNOWGLOBE", [(9, 1 + i) for i in range(9)], ["HOLLY", "BERRY", "WREATH", "STAR", "CANDLE", "BELLS", "CAROLS", "SANTA"],
            [("SNOWG", (1, 1)), ("SNOW", (0, -1)), ("GLOBE", (1, 0))], 75, "The SNOWG and SNOW near-misses are decoys."),
     ladder("hate", "love", "It's Christmas Eve. All you need is love."),
     letterezy("evening", "ae", 37, "Christmas ___ is tonight.", headline="Happy Christmas Eve!"),
     lingo("fr", "journey", ["voyage", "journée", "jouer", "jardin"], "Say “journey” in French", "One of these lasts only a day.",
           "How do you say \"journey\" in French? Heading home for the holidays? The obvious answer only lasts a day."),
    ]
    start = dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc)
    for i, p in enumerate(P):
        day, slot = divmod(i, 4)
        p["id"] = f"p{173 + i:03d}"
        p["at"] = (start + dt.timedelta(days=day, hours=(6, 9, 16, 19)[slot])).strftime("%Y-%m-%dT%H:%M:%SZ")
    return P

# Pin-only word ladders, one a day at 14:00 UTC (they don't go on Facebook)
EXTRA = [("cake", "pies", "Dessert's ready. What's your route?"), ("wolf", "moon", "A winter's night. How fast can you get there?"),
         ("lime", "pear", "A winter fruit bowl. What's your route?"), ("nose", "toes", "From your nose to your toes. How fast can you do it?"),
         ("mile", "walk", "A winter walk. What's your route?"), ("bird", "nest", "Home to roost. How fast can you do it?"),
         ("food", "feed", "Holiday feast. What's your route?"), ("card", "game", "Family game night. Only 3 moves."),
         ("cash", "card", "Last-minute shopping. Only 3 moves."), ("mask", "face", "Party time. What's your route?"),
         ("pink", "rose", "A winter bloom. How fast can you get there?"), ("cool", "heat", "Turn up the heat. What's your route?"),
         ("duck", "swan", "A frozen pond. What's your route?"), ("crab", "claw", "Can you get there? Every step is a real word.")]
def build_extra():
    start = dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc)
    X = []
    for i, (a, b, q) in enumerate(EXTRA):
        p = ladder(a, b, q)
        p["id"] = f"p{229 + i:03d}"
        p["at"] = (start + dt.timedelta(days=i, hours=14)).strftime("%Y-%m-%dT%H:%M:%SZ")   # its Pin time; no Facebook post
        X.append(p)
    return X

PIN_RANK = ["wordezy", "scramble", "warmezy", "search", "letterezy", "lingoezy", "sortezy", "linkezy"]   # by taps, best first
def pin_plan(P, X):
    """(puzzle, pin time) for 4 Pins a day."""
    out = []
    for day in range(14):
        ps = P[4 * day: 4 * day + 4]; base = dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc) + dt.timedelta(days=day)
        at = lambda h: (base + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        lad = next(p for p in ps if p["game"] == "ladder")
        best = sorted((p for p in ps if p["game"] != "ladder"), key=lambda p: PIN_RANK.index(p["game"]))[:2]
        out += [(lad, at(6)), (best[0], at(10)), (X[day], at(14)), (best[1], at(18))]
    return out

def check(P, X):
    """Nothing repeats an earlier answer, every Wordezy option is a real word, 4 posts a day, no game twice in a day."""
    import collections, pathlib, re, html
    old = {html.unescape(re.sub(r"<.*?>", "", m)).upper() for f in pathlib.Path(nov.SITE / "a").glob("p*/index.html")
           if int(f.parent.name[1:]) < 173 for m in re.findall(r"<h2[^>]*>(.*?)</h2>", f.read_text())}
    words = [p for p in P + X if p["game"] not in ("sortezy", "linkezy")]      # those two have generic answer titles
    for p in words:
        assert p["ans_title"].upper() not in old, (p["id"], p["ans_title"])
        if p["game"] == "wordezy":
            listed = [w.lower().strip(" ?") for w in re.split(r",| or ", p["sub"].split(".")[-1])]
            assert all(w in g.WZ_DICT for w in listed) and p["ans_title"].split()[-1].lower() in listed, (p["id"], listed)
    days = collections.defaultdict(list)
    for p in P: days[p["at"][:10]].append(p["game"])
    assert all(len(v) == 4 and len(set(v)) == 4 and "ladder" in v for v in days.values()), days
    assert len(P) == 56 and len(X) == 14 and len({p["ans_title"] for p in words}) == len(words)
    assert len({p["vis"] for p in P + X}) == 70

def publish(P, X):
    """Like nov.publish, but Facebook gets P and Pinterest gets pin_plan(P, X)."""
    import render, pins_index
    SITE = nov.SITE
    rep = list(render.render(P, "fb", SITE / "social" / "fb").items()) + list(render.render(P + X, "pin", SITE / "social" / "pin").items())
    bad = {k: v for k, v in rep if v["bad"] or not v["fonts"]}
    for k, v in bad.items(): print("LAYOUT", k, v)
    if bad: raise SystemExit("fix the layout problems above; nothing written")
    for i, p in enumerate(P + X):
        page = SITE / "a" / p["id"]; page.mkdir(parents=True, exist_ok=True)
        (page / "index.html").write_text(d.answer_page(p, nov.more_for(p, i)))
    ids = {p["id"] for p in P + X}
    posts = [x for x in json.load(open(SITE / "src/posts.json")) if x["id"] not in ids]
    for p in P:
        posts.append({"id": p["id"], "at": p["at"], "game": p["game"],
                      "caption": p["caption"].format(link=nov.play_link(p, "facebook")) + "\n\n" + nov.TAGS[p["game"]]})
    posts.sort(key=lambda x: x["at"])
    (SITE / "src/posts.json").write_text(json.dumps(posts, indent=1, ensure_ascii=False))
    pins = [x for x in json.load(open(SITE / "src/pins.json")) if x["id"] not in ids]
    for p, at in pin_plan(P, X):
        board = nov.BOARD.get(p["game"], "word")
        first = p["caption"].split("\n\n")[0]
        desc = f"{first} Tap the Pin to play today's free puzzle at bgameworld.com. {nov.KEYWORDS[board]}"
        assert len(desc) <= 500 and len(p["pin_title"]) <= 100, p["id"]
        pins.append({"id": p["id"], "at": at, "board": board, "game": p["game"], "title": p["pin_title"],
                     "description": desc, "link": nov.play_link(p, "pinterest"),
                     "image": f"https://bgameworld.com/social/pin/{p['id']}.jpg", "bytes": (SITE / "social/pin" / f"{p['id']}.jpg").stat().st_size})
    pins.sort(key=lambda x: x["at"])
    (SITE / "src/pins.json").write_text(json.dumps(pins, indent=1, ensure_ascii=False))
    pins_index.build()
    print(f"{len(P)} posts + {len(X)} Pin-only ladders: images, answer pages, posts.json ({len(posts)}), pins.json ({len(pins)})")

if __name__ == "__main__":
    P, X = build_puzzles(), build_extra(); check(P, X); publish(P, X)
