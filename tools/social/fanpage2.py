"""The Mr. Bean fan page, second batch: 21 Dec 2026 - 3 Jan 2027, in the new look (themes.py: Christmas Night
until 6 Jan, then Bold Pop). Same rhythm as fanpage.py: a ladder at 10:00, a search or scramble at 20:00 and a poll
at 15:00 (UTC). Adds to src/fanposts.json after the first batch (ids mb29+, mbp15+); nothing already posted changes.

    python3 fanpage2.py
"""
import json, datetime as dt
import design as d
import themes
import fanpage as F
from nov import ladder, scramble

SITE = d.SITE
START = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
FIRST_PUZZLE, FIRST_POLL = 29, 15

LADDERS = [
    ("bean", "tree", "Christmas tree shopping, Bean style. Will it fit on the Mini?"),
    ("bean", "snow", "Snow on the ground. Time for a snowball fight."),
    ("bean", "star", "Who's putting the star on top? Careful on that chair."),
    ("bean", "card", "Writing Christmas cards. Guess who gets the first one."),
    ("mini", "bell", "Merry Christmas! Jingle all the way home in the Mini."),
    ("bean", "sock", "Stockings up. Whose sock is the biggest?"),
    ("mini", "toys", "A trip to the toy shop. Just looking, of course."),
    ("bean", "wrap", "Wrapping presents. How much tape is too much?"),
    ("mini", "cold", "A frosty morning. Will the Mini start?"),
    ("mini", "home", "Driving home after the holidays, the Bean way."),
    ("bean", "hats", "Party hats on. It's New Year's Eve!"),
    ("mini", "wish", "Happy New Year! Make a wish."),
    ("bean", "hill", "Snow day! Sledging down the hill in the park."),
    ("bean", "deer", "Spot the reindeer. A quick one: 3 moves."),
]
SEARCHES = [
    ("STOCKING", "Hang it up and hope nobody mixes up the presents."),
    ("SNOWMAN", "Building a snowman in the park, with a very tweedy scarf."),
    ("PRESENTS", "Wrapped in newspaper, of course."),
    ("NATIVITY", "That nativity scene in the department store. Hands off!"),
    ("COUNTDOWN", "Counting down to midnight on New Year's Eve."),
    ("CRACKER", "Pull the cracker. Who gets the paper hat?"),
    ("TINSEL", "A bit of tinsel never hurt anyone."),
]
SCRAMBLES = [
    ("elves", 51, "Santa's busy little helpers."),
    ("jingle", 52, "___ bells, ___ bells..."),
    ("chimney", 55, "Santa's way in."),
    ("sleigh", 56, "Santa's ride across the sky."),
    ("pudding", 58, "Christmas dessert, with a coin hidden inside."),
    ("gravy", 57, "Pour it over the Christmas dinner."),
    ("party", 54, "A New Year's party, with one very odd host."),
]
POLLS = [
    ("Christmas at Mr. Bean's?", "Yes, best Christmas ever", "No, I'd hide the turkey"),
    ("Which Christmas job would he be worst at?", "Wrapping the presents", "Cooking the turkey"),
    ("Who should he spend Christmas with?", "Irma Gobb", "Just Teddy"),
    ("Which would you rather share with him?", "A ride in the Mini", "Christmas dinner"),
    ("Best present for Mr. Bean?", "A new padlock for the Mini", "A brand new teddy bear"),
    ("Funniest place to bump into him?", "A department store at Christmas", "The swimming pool"),
    ("Which would he win?", "A snowball fight", "A Christmas cracker pull"),
    ("How would he decorate the tree?", "With everything in the flat", "With nothing but Teddy"),
    ("Which snack?", "A sandwich made on a park bench", "A slice of Christmas pudding"),
    ("New Year's Eve plan?", "His party, with all the odd guests", "Staying in with Teddy"),
    ("His New Year's resolution?", "Drive the Mini more carefully", "Never queue again"),
    ("Better way to spend New Year's Day?", "A Mr. Bean marathon", "A long walk in the snow"),
    ("What does he do at midnight?", "Falls asleep at 11:59", "Sets off fireworks indoors"),
    ("Which would you watch first this year?", "The Christmas episode", "The holiday film"),
]

POLL_XMAS = """
.post{background:radial-gradient(130% 75% at 50% 0%,#1E3270 0%,#0F1D48 52%,#091333 100%);color:#fff;position:relative;padding-top:48px}
.post::before{content:"";position:absolute;inset:0;background-image:SNOW;background-size:140px 140px;opacity:.55;pointer-events:none}
.post>*{position:relative;z-index:1}.post>.lights{position:absolute;top:0;left:0;z-index:2}
.top{color:#F4C95D}.top b{background:#D7263D;color:#fff}
h1{color:#fff}
.o{border-color:#fff;box-shadow:0 0 0 2px rgba(255,255,255,.15),0 10px 26px rgba(0,0,0,.35);color:#121212}
.a i{background:#F4C95D}.b i{background:#7FD1AE}
.or{color:#C9D4F2}.foot{color:#C9D4F2}
""".replace("SNOW", themes.SNOW)

_plain_poll = F.poll_html
def poll_html(q, a, b):
    h = _plain_poll(q, a, b).replace("</style>", POLL_XMAS + "</style>", 1)
    return h.replace('<div class="post">', '<div class="post">' + themes._lights(540), 1)

def build():
    P, k = [], FIRST_PUZZLE - 1
    for day in range(14):
        a, b, q = LADDERS[day]
        p1 = ladder(a, b, q)
        if day % 2 == 0:
            w, line = SEARCHES[day // 2]; p2 = F.search_themed(w, 400 + day, line)
        else:
            w, seed, hint = SCRAMBLES[day // 2]; p2 = scramble(w, seed, hint)
        for p, hour in ((p1, 10), (p2, 20)):
            k += 1
            p["id"] = f"mb{k:02d}"; p["kind"] = "puzzle"
            p["at"] = (START + dt.timedelta(days=day, hours=hour)).strftime("%Y-%m-%dT%H:%M:%SZ")
            p["theme"] = themes.theme_for(p["at"])
            P.append(p)
    return P

def main():
    import render
    out = SITE / "social" / "fan"; out.mkdir(parents=True, exist_ok=True)
    P = build()
    rep = render.render(P, "fb", out)
    bad = {k: v for k, v in rep.items() if v["bad"] or not v["fonts"]}
    polls = [dict(id=f"mbp{FIRST_POLL + i:02d}", q=q, a=a, b=b, at=(START + dt.timedelta(days=i, hours=15)).strftime("%Y-%m-%dT%H:%M:%SZ"))
             for i, (q, a, b) in enumerate(POLLS)]
    F.poll_html = poll_html  # render_polls draws with this
    bad_polls = F.render_polls(polls, out)
    if bad or bad_polls: raise SystemExit(f"layout problems: {bad} {bad_polls}")
    rows = [{"id": p["id"], "page": F.PAGE, "kind": "puzzle", "game": p["game"], "at": p["at"], "image": f"social/fan/{p['id']}.png",
             "caption": p["caption"].format(link=F.play_link(p)) + "\n\n" + F.TAGS["puzzle"]} for p in P]
    rows += [{"id": p["id"], "page": F.PAGE, "kind": "poll", "at": p["at"], "image": f"social/fan/{p['id']}.png",
              "caption": f"{p['q']} 😂\n\nA: {p['a']}\nB: {p['b']}\n\n{F.TAGS['poll']}"} for p in polls]
    path = SITE / "src" / "fanposts.json"
    old = [r for r in json.loads(path.read_text()) if r["id"] not in {r["id"] for r in rows}]
    assert all(r["at"] < START.strftime("%Y-%m-%dT%H:%M:%SZ") for r in old), "first batch overlaps this one"
    allrows = sorted(old + rows, key=lambda r: r["at"])
    path.write_text(json.dumps(allrows, indent=1, ensure_ascii=False))
    print(f"{len(P)} puzzles + {len(polls)} polls added ({rows[0]['at'][:10]} to {max(r['at'] for r in rows)[:10]}); src/fanposts.json now has {len(allrows)}")

if __name__ == "__main__":
    main()
