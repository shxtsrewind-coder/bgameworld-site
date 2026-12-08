"""A Mr. Bean puzzle pack for the fan page, posted by hand: 100 puzzles as pictures and videos, plus 30 polls.

No answers anywhere: each picture is the puzzle alone, and each video counts down from 10 and ends on
"Time's up! Play it free" instead of the answer, so the only way to check is to play. Word ladders open
that exact ladder in Wordezy Ladder (?from=&to=); the other games open today's puzzle. No Mr. Bean
pictures or clips: BGameWorld's own design, with Mr. Bean only in the words.

    python3 mrbean_pack.py OUT      # writes OUT/MrBean-Puzzle-Pack/ (pictures/, videos/, polls/, captions.csv, README.txt)
"""
import csv, sys, json, shutil, pathlib, tempfile, itertools
import numpy as np
import gamedata as g
import design as d
import shorts as sh
from nov import ladder, scramble, letterezy
from fanpage import search_themed, POLLS as POLLS_1, render_polls

SITE = d.SITE
UTM = "utm_source=facebook&utm_medium=fanpage&utm_campaign=mrbean"
FAN = "A fan-made puzzle. Not affiliated with Mr. Bean or Rowan Atkinson."
TAGS = "#MrBean #RowanAtkinson #wordpuzzle #brainteaser #puzzle #funny"
POLL_TAGS = "#MrBean #RowanAtkinson #comedy #funny #classic"
GROUP = "Love puzzles? Join our BGameWorld group for a new one every day: [GROUP LINK]"

# ------------------------------------------------------------------ the puzzles
LADDERS = [  # 4-letter word ladders: Wordezy Ladder opens each one from its link
    ("bean", "mini", "Get BEAN back to his MINI before someone takes his parking spot."),
    ("mini", "lock", "He never leaves the Mini without its padlock."),
    ("bean", "hair", "Haircut time. Would you trust him with the scissors?"),
    ("bean", "swim", "Off to the pool. Mind the high diving board."),
    ("mini", "cake", "Party time. Who's getting the first slice?"),
    ("bean", "golf", "A round of crazy golf, Bean style."),
    ("bean", "sand", "A day at the beach. What could possibly go wrong?"),
    ("bean", "park", "Lunch in the park. Anyone for a sandwich?"),
    ("bean", "gift", "What's in the box? Only one way to find out."),
    ("mini", "park", "Parking the Mini, the Bean way."),
    ("bean", "film", "Off to the cinema. Popcorn ready?"),
    ("bean", "road", "Road trip! Are we there yet?"),
    ("mini", "dive", "From the Mini to the diving board in 3 moves. Easy, or is it?"),
    ("bean", "coat", "That tweed jacket is a classic. Quick one."),
    ("bean", "tree", "Christmas tree time. Who's putting the star on top?"),
    ("bean", "bell", "Jingle all the way. Only 3 moves."),
    ("bean", "star", "Top of the tree. Can you get there in 4?"),
    ("bean", "wrap", "Wrapping presents, Bean style. Lots and lots of tape."),
    ("bean", "cook", "Dinner's on him tonight. Brave?"),
    ("bean", "duck", "Feeding the ducks in the park."),
    ("mini", "wash", "Wash day at the launderette."),
    ("bean", "book", "Quiet please, this is a library."),
    ("bean", "bath", "Bath time. Rubber duck optional."),
    ("mini", "fast", "The Mini at full speed. Hold on tight."),
    ("bean", "test", "Exam day. Pencils sharpened?"),
    ("bean", "desk", "Back to school. Which desk is his?"),
    ("mini", "tyre", "Flat tyre? Not a problem for Mr. Bean."),
    ("bean", "tent", "Camping weekend. Who's putting up the tent?"),
    ("bean", "hats", "Trying on hats in the shop. Which one suits him?"),
    ("bean", "pies", "Picnic time. Who brought the pies?"),
    ("bean", "boot", "One boot on, one boot off. Getting dressed in a hurry."),
    ("mini", "ring", "Wedding day. Don't lose the ring."),
    ("mini", "kite", "A windy day in the park. Perfect for a kite."),
    ("mini", "menu", "A table for one, please. Can I see the menu?"),
    ("mini", "lamp", "Lights out. Where did he put the lamp?"),
    ("bean", "swan", "A quiet afternoon by the pond. Mind the swans."),
    ("mini", "bike", "No Mini today. He's on his bike."),
    ("bean", "band", "The brass band is in town. Ready to march?"),
    ("mini", "joke", "Think this one's a joke? Try it."),
    ("bean", "snow", "Snow day! Snowball fight, anyone?"),
]
SCRAMBLES = [  # (word, hint on the picture)
    ("teddy", "Mr. Bean's best friend."), ("haircut", "Just a little off the top?"), ("padlock", "Keeps the Mini safe."),
    ("camera", "He films everything on holiday."), ("waiter", "Is everything all right, sir?"), ("golfer", "Crazy golf, all over town."),
    ("sleigh", "Santa's ride."), ("jumper", "Knitted, with a reindeer on it."), ("goggles", "Swimming pool essential."),
    ("passport", "Don't forget it on holiday."), ("picnic", "Lunch on a park bench."), ("teapot", "Time for a cuppa."),
    ("kettle", "Put it on for a brew."), ("pillow", "Bedtime. Fluff it up first."), ("trolley", "Supermarket chaos on wheels."),
    ("mirror", "Check your tie before you go out."), ("piano", "Fancy a sing-song?"), ("trumpet", "Loud and brassy."),
    ("napkin", "Tuck it in before dinner."), ("pencil", "Exam day essential."), ("ticket", "Don't lose it on the train."),
    ("sandals", "Beach shoes."),
]
LETTERS = [  # Letterezy: (7-letter word, 2 extra letters, hint)
    ("trouble", "be", "what he always seems to find."), ("blanket", "bl", "cosy on a cold night."), ("biscuit", "ae", "dunk it in your tea."),
    ("custard", "rs", "pour it on the pudding."), ("cushion", "io", "plump it up on the sofa."), ("popcorn", "an", "a cinema snack."),
    ("library", "ag", "shh! Quiet, please."), ("lettuce", "ae", "the green bit in a sandwich."), ("cracker", "bp", "pull it at Christmas dinner."),
    ("pudding", "de", "dessert after Christmas dinner."), ("balloon", "ad", "party decoration. Don't let it pop."),
    ("bicycle", "ae", "no Mini today. Two wheels instead."), ("bandage", "ae", "oops. That'll need one."),
    ("luggage", "ae", "too many bags for one holiday."), ("pancake", "bn", "flip it!"), ("camping", "ai", "a weekend in a tent."),
]
SEARCHES = [  # (word, line)
    ("ARMCHAIR", "The comfiest seat in the house, even on the roof of a Mini."),
    ("SANDWICH", "The most famous sandwich ever made on a park bench."),
    ("FIREWORKS", "The quickest way to paint a room. Don't try it at home."),
    ("TURKEY", "Not a good hat for Christmas dinner."),
    ("SWIMMING", "Swimming trunks on, the high board is waiting."),
    ("HOLIDAY", "A train ticket, a camera and a lot of luck."),
    ("DENTIST", "Open wide. This might hurt a little."),
    ("PRESENTS", "Wrapping presents, one sticky mess at a time."),
    ("SNOWMAN", "Cold outside? Perfect snowman weather."),
    ("CHRISTMAS", "Merry Christmas from all of us, and from Teddy."),
    ("BIRTHDAY", "A party hat, a table for one and a card he wrote himself."),
    ("COUNTDOWN", "Ten, nine, eight... staying up till midnight?"),
    ("CHURCH", "Sunday service. Try not to nod off."),
    ("RESTAURANT", "A table for one, please. And no surprises."),
    ("LAUNDERETTE", "Wash day. Bring a book and plenty of coins."),
    ("SUPERMARKET", "Shopping trip. What's on the list?"),
    ("TELEVISION", "Nothing on? Try moving the aerial."),
    ("DECKCHAIR", "A day at the beach. Can he get it to stand up?"),
    ("SANDCASTLE", "Bucket, spade and a lot of patience."),
    ("ROUNDABOUT", "Round and round the roundabout. Which exit?"),
    ("TOOTHBRUSH", "Bedtime routine. Don't forget your teeth."),
    ("HOSPITAL", "Just a quick check-up. Or is it?"),
]
BOX = ["Even Teddy got this one.", "Faster than the Mini on a clear road?", "No peeking. Teddy is watching.",
       "Quicker than making a sandwich on a park bench?", "Easier than parking the Mini. Probably.", "Solve it before the kettle boils."]
INTROS = ["Mr. Bean edition 🧩", "Quick one for Mr. Bean fans 🧩", "Bean fans, this one's for you 👀", "Can you beat Mr. Bean to it? ⏱️"]

POLLS_2 = [
    ("Christmas dinner with Mr. Bean?", "Yes, I'd love the chaos", "No, I want to keep my turkey"),
    ("He'd be better at...", "Cooking", "DIY"),
    ("Which is funnier?", "The TV series", "The animated series"),
    ("Where would you rather bump into him?", "The library", "The swimming pool"),
    ("Who'd win a staring contest?", "Mr. Bean", "Teddy"),
    ("Best way to watch Mr. Bean?", "With the whole family", "On my own, laughing out loud"),
    ("Most iconic?", "The green Mini", "The tweed jacket"),
    ("Which job would he be worst at?", "Waiter", "Babysitter"),
    ("Mr. Bean at a wedding is...", "The best guest", "A disaster waiting to happen"),
    ("Your first Mr. Bean memory?", "Watching it on TV", "Watching clips online"),
    ("Which is more Mr. Bean?", "Saying nothing at all", "Muttering to himself"),
    ("Holiday with him?", "A road trip in the Mini", "A beach in the south of France"),
    ("Who would you rather sit next to in an exam?", "Mr. Bean", "Anyone else"),
    ("His New Year's resolution?", "Learn to drive properly", "Buy Teddy a friend"),
    ("Would you share a flat with him?", "Yes, never a dull day", "No way"),
    ("Better day out?", "The funfair", "The seaside"),
]

def build():
    lad = [ladder(a, b, q) | {"line": q} for a, b, q in LADDERS]
    scr = [scramble(w, 500 + i, h) | {"line": INTROS[i % 4], "box": BOX[i % len(BOX)]} for i, (w, h) in enumerate(SCRAMBLES)]
    let = [letterezy(w, ex, 600 + i, h) | {"line": INTROS[(i + 2) % 4], "sub": f"Hint: {h[0].upper()}{h[1:]}", "box": BOX[(i + 3) % len(BOX)]} for i, (w, ex, h) in enumerate(LETTERS)]
    sea = [search_themed(w, 700 + i, line) | {"line": line} for i, (w, line) in enumerate(SEARCHES)]
    # mix them so the same game never runs twice in a row: ladder, other, ladder, other...
    others = [x for x in itertools.chain.from_iterable(itertools.zip_longest(sea, scr, let)) if x]
    P = []
    for i in range(max(len(lad), len(others))):
        if i < len(lad): P.append(lad[i])
        if i < len(others): P.append(others[i])
    for k, p in enumerate(P, 1): p["id"] = f"mb{k:03d}"
    assert len(P) == 100 and len({ask(p) for p in P}) == 100, (len(P), "duplicate puzzles")
    return P

def link(p, fmt):
    extra = p["link_params"] + "&" if p.get("link_params") else ""
    return f"{d.game(p['game'])['url']}/?{extra}{UTM}&utm_content={p['id']}-{fmt}"

def ask(p):
    """The puzzle in words, from the post caption (its first paragraph), without the search's own intro line."""
    return p["caption"].split("\n\n")[0]

def captions(p):
    g_ = d.game(p["game"]); lad = p["game"] == "ladder"
    play = "play this exact ladder free" if lad else f"play today's {g_['name']} free"
    body = ask(p) if p["game"] in ("ladder", "search") else f"{p['line']}\n\n{ask(p)}"
    pic = f"{body}\n\nComment your answer 👇 Then {play}: link in the first comment.\n\n{TAGS}"
    vid = f"{body}\n\nCan you solve it before the timer runs out? ⏱️ Comment your answer 👇 Then {play}: link in the first comment.\n\n#reels {TAGS}"
    first = "Play this exact ladder free, no download: {}" if lad else f"Play {g_['name']} free, no download: {{}}"
    return pic, vid, first.format(link(p, "picture")), first.format(link(p, "video"))

# ------------------------------------------------------------------ a "Mr. Bean fans" pill on every game band (pictures and videos)
PILL_CSS = f""".band .fanpill{{margin-left:auto;align-self:center;background:{d.INK};color:#fff;font:700 13px/1 "Libre Franklin",sans-serif;
  letter-spacing:.06em;text-transform:uppercase;padding:8px 11px;border-radius:999px;white-space:nowrap}}"""
def with_pill(html):
    return html.replace("</small></span></div>", '</small></span><span class="fanpill">Mr. Bean fans</span></div>', 1).replace("</style>", PILL_CSS + "</style>", 1)
_post_html = d.post_html
d.post_html = lambda p, kind="fb", **kw: with_pill(_post_html(p, kind, **kw))      # render.render() draws the pictures with this

def flavour(p):
    """The Mr. Bean line under a video's countdown: the ladder's or search's line, or the scramble/Letterezy hint."""
    return p["line"] if p["game"] in ("ladder", "search") else p["box"]

# ------------------------------------------------------------------ videos: the countdown, then "Time's up! Play it free" (no answer)
END = 3.5
VCSS = f""".end h2{{margin-top:30px}}.end .fan{{position:absolute;left:30px;right:30px;bottom:28px;margin:0;font:500 15px/1.35 "Libre Franklin",sans-serif;color:{d.INK3}}}
.mb{{position:absolute;left:28px;right:28px;top:796px;border:2.5px solid {d.INK};border-radius:16px;padding:14px 18px;background:#FBF8F1}}
.mb small{{display:block;font:700 13px/1 "Libre Franklin",sans-serif;letter-spacing:.08em;text-transform:uppercase;color:{d.INK3}}}
.mb p{{margin:7px 0 0;font:600 21px/1.3 "Libre Franklin",sans-serif;color:{d.INK}}}"""

def vpage(p, state, k=10):
    g_ = d.game(p["game"])
    if state != "end":
        html = with_pill(sh.page(p, "count", k))
        box = f'<div class="mb"><small>Mr. Bean fan puzzle</small><p>{d.e(flavour(p))}</p></div>' if flavour(p) else ""
        html = html.replace("</div></body>", box + "</div></body>", 1)
        return html.replace(f'Answer in {k} second{"s" * (k != 1)}', "Comment your answer before time's up").replace("</style>", VCSS + "</style>", 1)
    what = "this exact ladder" if p["game"] == "ladder" else f"today's {d.e(g_['name'])}"
    body = (f'<div class="s end"><img src="file://{SITE}/logo.webp" alt=""><h2>Time\'s up!</h2>'
            f'<p>Got it? Comment your answer, then play {what} free at bgameworld.com.</p>'
            f'<span class="pill">Play free: link in the comments</span><p class="fan">{FAN}</p></div>')
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{d.FONT}{d.VIS_CSS}{sh.CSS}{VCSS}</style></head><body>{body}</body></html>'

def soundtrack(path, total, sr=48000):
    a = np.zeros(int((total + 1) * sr))
    def add(sig, s):
        i = int(s * sr); a[i:i + len(sig)] += sig[:max(0, len(a) - i)]
    add(sh.tone(523, .18, 18, .16), .05); add(sh.tone(784, .25, 14, .14), .14)
    for k in range(sh.COUNT):
        add(sh.tone(1800 if k < 7 else 2300, .05, 90, .12 if k < 7 else .18), sh.INTRO + k)
    t = sh.INTRO + sh.COUNT                                   # time's up: a buzzer, then a bright "go play" chime
    add(sh.tone(196, .45, 6, .22), t - .02); add(sh.tone(147, .5, 6, .18), t + .05)
    for j, f in enumerate((660, 880, 990)): add(sh.tone(f, .6, 5, .15), t + .5 + .09 * j)
    pcm = (np.clip(a[:int(total * sr)], -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.repeat(pcm[:, None], 2, axis=1).tobytes())

def videos(P, out):
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True); report = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
        for p in P:
            name = f"{p['id']}-{p['game']}.mp4"
            if (out / name).exists(): continue
            tmp = pathlib.Path(tempfile.mkdtemp()); html = tmp / "s.html"
            def shot(n, state, k=10):
                html.write_text(vpage(p, state, k)); pg.goto(f"file://{html}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(60)
                pg.screenshot(path=str(tmp / f"{n}.png")); return pg.evaluate(sh.OVER) if state != "end" else []
            html.write_text(vpage(dict(p, szoom=1), "count")); pg.goto(f"file://{html}"); pg.evaluate("document.fonts.ready")
            p["szoom"] = round(pg.evaluate(sh.FIT), 3)
            bad = []
            for k in range(10, 0, -1): bad += shot(f"c{k}", "count", k)
            shot("end", "end")
            report[p["id"]] = sorted(set(bad))
            seq = [("c10", sh.INTRO + 1)] + [(f"c{k}", 1) for k in range(9, 0, -1)] + [("end", END)]
            (tmp / "list.txt").write_text("".join(f"file '{tmp / n}.png'\nduration {t}\n" for n, t in seq) + f"file '{tmp}/end.png'\n")
            total = sh.INTRO + sh.COUNT + END
            soundtrack(tmp / "a.wav", total)
            x, y, w, h = sh.BAR
            sh.ff("-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-f", "lavfi", "-i", f"color=c=white:s={w}x{h}:r={sh.FPS}", "-i", str(tmp / "a.wav"),
                  "-filter_complex",
                  f"[0:v]fps={sh.FPS},format=yuv420p[base];"
                  f"[base][1:v]overlay=x='if(between(t,{sh.INTRO},{sh.INTRO + sh.COUNT}),{x}+{w}*(1-(t-{sh.INTRO})/{sh.COUNT}),2000)':y={y}:shortest=1:eval=frame,format=yuv420p[v]",
                  "-map", "[v]", "-map", "2:a", "-t", f"{total}", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-r", str(sh.FPS),
                  "-g", str(sh.FPS * 2), "-keyint_min", str(sh.FPS * 2), "-sc_threshold", "0", "-profile:v", "high", "-pix_fmt", "yuv420p",
                  "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out / name))
            shutil.rmtree(tmp)
        b.close()
    return report

# ------------------------------------------------------------------ the pack
README = """MR. BEAN PUZZLE PACK  ·  made for your Mr. Bean fan page
==========================================================

WHAT'S INSIDE
  pictures/   100 puzzle pictures (1080 x 1350, for normal photo posts)
  videos/     the same 100 puzzles as vertical videos (1080 x 1920, about 14 seconds, for Reels)
  polls/      30 "A or B" Mr. Bean polls (1080 x 1350 text cards)
  captions.csv  one row per file: the caption to paste, the first comment, and an optional group comment.
                Open it with Excel or Google Sheets.

NO ANSWERS, ON PURPOSE
  The pictures show only the puzzle. The videos count down from 10 and end on
  "Time's up! Play it free" instead of the answer. The only way to check is to play,
  so every puzzle sends people to the game.
  Word ladders (40 of them) open THAT EXACT ladder in Wordezy Ladder. Word searches,
  scrambles and Letterezy open today's puzzle in that game.

HOW TO POST ONE
  1. Pick a file, for example pictures/mb001-ladder.png (or videos/mb001-ladder.mp4 as a Reel).
  2. Find its row in captions.csv and paste the "caption" into the post.
  3. Once it's up, paste "first_comment" as the Page's first comment (that's the link).
  4. Optional: add "group_comment" as a second comment. Replace [GROUP LINK] with your
     BGameWorld group link first (you can do it once for the whole column with Find & Replace).
  Don't post the picture and the video of the same puzzle on the same day: space them out by a few weeks.
  The links already carry tracking (utm_content = file name), so the admin page shows which posts bring players.

KEEPING THE PAGE SAFE
  Everything here is BGameWorld's own design: no Mr. Bean photos, clips or logos. Keep the Page
  labelled as a fan page. The videos end with "A fan-made puzzle. Not affiliated with Mr. Bean or
  Rowan Atkinson."
"""

def main(out_root):
    import render
    root = pathlib.Path(out_root) / "MrBean-Puzzle-Pack"
    for sub in ("pictures", "videos", "polls"): (root / sub).mkdir(parents=True, exist_ok=True)
    P = build()
    tmp = pathlib.Path(tempfile.mkdtemp())
    rep = render.render(P, "fb", tmp)
    bad = {k: v["bad"] for k, v in rep.items() if v["bad"] or not v["fonts"]}
    if bad: raise SystemExit(f"picture layout problems: {bad}")
    for p in P: shutil.move(str(tmp / f"{p['id']}.png"), root / "pictures" / f"{p['id']}-{p['game']}.png")
    polls = [dict(id=f"poll{i + 1:02d}", q=q, a=a, b=b) for i, (q, a, b) in enumerate(POLLS_1 + POLLS_2)]
    bad = render_polls(polls, root / "polls")
    if bad: raise SystemExit(f"poll layout problems: {bad}")
    vrep = videos(P, root / "videos")
    vbad = {k: v for k, v in vrep.items() if v}
    if vbad: raise SystemExit(f"video layout problems: {vbad}")
    rows = []
    for p in P:
        pic, vid, c1, c2 = captions(p)
        rows.append({"file": f"pictures/{p['id']}-{p['game']}.png", "type": "picture", "game": d.game(p["game"])["name"], "caption": pic, "first_comment": c1, "group_comment": GROUP})
        rows.append({"file": f"videos/{p['id']}-{p['game']}.mp4", "type": "video (Reel)", "game": d.game(p["game"])["name"], "caption": vid, "first_comment": c2, "group_comment": GROUP})
    for p in polls:
        rows.append({"file": f"polls/{p['id']}.png", "type": "poll", "game": "", "caption": f"{p['q']} 😂\n\nA: {p['a']}\nB: {p['b']}\n\nComment A or B 👇\n\n{POLL_TAGS}",
                     "first_comment": f"Like puzzles too? Play free word games, no download: https://bgameworld.com/?{UTM}&utm_content={p['id']}", "group_comment": GROUP})
    for r in rows:
        assert (root / r["file"]).exists(), r["file"]
        assert r["first_comment"].count("https://") == 1 and "{" not in r["caption"] and "http" not in r["caption"], r["file"]
    with open(root / "captions.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (root / "README.txt").write_text(README, encoding="utf-8")
    print(len(P), "puzzles,", len(polls), "polls,", len(rows), "caption rows ->", root)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/mrbean")
