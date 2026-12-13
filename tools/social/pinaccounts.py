"""Three more Pinterest accounts (3, 4 and 5), each with its own Pins and its own look, uploaded by CSV
(Settings > Import content > Upload .csv: no claimed website needed). 60 Pins each, 2 a day, 14 Dec - 12 Jan.

Pinterest's spam rules ban running several accounts to flood it with repetitive content, so nothing here
repeats across accounts or earlier posts: every account has its own word ladders, printable sheets and
language quizzes, its own Pin design, its own board names and title wording, and its own posting hours.

Per account: 24 word ladders (the Pin opens that exact ladder in Wordezy Ladder), 6 large-print and 6 kids
printable sheets (two Pin designs each, linking to the sheet's page on printables.bgameworld.com) and 12
Lingoezy false-friend quizzes. Links carry utm_campaign=pinterest-<n>, so the admin page shows each account's
visitors, which Pin they tapped (utm_content) and who signed up.

    python3 pinaccounts.py          # builds the printables (all sheets), renders the Pins, writes data/pinaccounts/*.csv
"""
import csv, json, re, glob, random, pathlib, tempfile, shutil, datetime as dt
from playwright.sync_api import sync_playwright
import gamedata as g, design as d, nov
import printables as pr

SITE = d.SITE
E = d.e
OUTDIR = pathlib.Path(__file__).parent / "data" / "pinaccounts"
IMG = SITE / "social" / "pinx"                      # served at https://bgameworld.com/social/pinx/<acct>/<id>.jpg
START = dt.date(2026, 12, 14)          # first upload slipped from 11 Dec to 14 Dec
DAYS = 30

ACCTS = {
    "3": dict(style="sun", hours=(7, 17), boards={
        "ladder": "Word Ladder Puzzles", "large": "Large Print Word Searches", "kids": "Kids Printable Puzzles", "lingo": "Language Learning Games"}),
    "4": dict(style="navy", hours=(9, 19), boards={
        "ladder": "Word Ladder Brain Teasers", "large": "Large Print Puzzles for Adults", "kids": "Printables for Kids and Classroom", "lingo": "Vocabulary Quizzes for Language Learners"}),
    "5": dict(style="paper", hours=(11, 21), boards={
        "ladder": "Daily Word Games", "large": "Easy to Read Word Searches", "kids": "Fun Activities for Kids", "lingo": "Foreign Language Quizzes"}),
}

# ------------------------------------------------------------------ word ladders (72, none posted before)
LADDERS = """head tail|hard easy|wild tame|give take|seed tree|dusk dawn|duck swan|ball game|card deck|read book|find seek|rise fall|
real fake|more less|gold coin|cash card|mail post|hill peak|tide wave|farm crop|corn meal|rice bowl|soup bowl|mint leaf|face nose|lips kiss|
milk cows|wind gale|lamp dark|cats dogs|bird nest|bees hive|mice rats|book page|page line|note song|band tune|calm rage|kind mean|fair game|
tall tiny|warm cool|loud soft|near away|food meal|nuts seed|camp fire|salt dish|vest coat|silk wool|ship sail|sail boat|road lane|lane path|
path walk|walk ride|ride bike|bike lane|save cash|coin toss|hero king|king lord|bone dogs|cats milk|cave bats|nest tree|stem leaf|pots pans|
fork dish|deal card|card game|dice roll"""
LADDERS = [tuple(x.split()) for x in LADDERS.replace("\n", "").split("|")]

# ------------------------------------------------------------------ printable sheets (36 new, 12 per account)
def S(acct, slug, kind, level, title, theme, color, words):
    board = "kids" if level == "kids" else ("word-searches" if kind == "search" else "word-puzzles")
    return dict(acct=acct, slug=slug, kind=kind, level=level, title=title, theme=theme, color=color, board=board, words=words)

SHEETS = [
 # account 3
 S("3", "winter-wonderland-large-print-word-search", "search", "large", "Winter Wonderland Large Print Word Search", "winter", "#2F6FD1",
   "SNOWFLAKE BLANKET FIREPLACE ICICLE MITTENS SCARF SLEIGH FROST COCOA SNOWMAN CABIN WOOL"),
 S("3", "hot-drinks-large-print-word-search", "search", "large", "Hot Drinks Large Print Word Search", "hot drinks", "#8B4513",
   "COCOA COFFEE TEA CIDER LATTE MOCHA CHAI CREAM SUGAR HONEY MUG KETTLE"),
 S("3", "bird-watching-large-print-word-search", "search", "large", "Bird Watching Large Print Word Search", "garden birds", "#1E7B4F",
   "ROBIN SPARROW CARDINAL BLUEJAY WREN FINCH OWL DOVE HAWK EAGLE HERON GOOSE"),
 S("3", "kitchen-large-print-word-search", "search", "large", "In the Kitchen Large Print Word Search", "the kitchen", "#C8102E",
   "OVEN KETTLE TOASTER SPATULA WHISK LADLE COLANDER APRON PANTRY SKILLET GRATER TEAPOT"),
 S("3", "garden-flowers-large-print-word-search", "search", "large", "Garden Flowers Large Print Word Search", "flowers", "#B5338A",
   "ROSE TULIP DAISY LILY PANSY IRIS POPPY ORCHID VIOLET PEONY DAHLIA LUPIN"),
 S("3", "new-year-large-print-word-search", "search", "large", "New Year Large Print Word Search", "New Year", "#6A3FB5",
   "MIDNIGHT FIREWORKS COUNTDOWN RESOLUTION CONFETTI TOAST PARTY CHEER CALENDAR JANUARY HOPE FRESH"),
 S("3", "farm-animals-word-search-for-kids", "search", "kids", "Farm Animals Word Search for Kids", "farm animals", "#E07A00",
   "COW PIG HORSE SHEEP GOAT DUCK HEN DOG CAT GOOSE"),
 S("3", "ocean-animals-word-search-for-kids", "search", "kids", "Ocean Animals Word Search for Kids", "ocean animals", "#0E7C9B",
   "WHALE SHARK CRAB CORAL SEAL OCTOPUS DOLPHIN STARFISH TURTLE SQUID"),
 S("3", "space-word-search-for-kids", "search", "kids", "Space Word Search for Kids", "space", "#3D348B",
   "MOON STAR SUN PLANET ROCKET COMET MARS EARTH ORBIT ASTRONAUT"),
 S("3", "fruit-word-scramble-for-kids", "scramble", "kids", "Fruit Word Scramble for Kids", "fruit", "#D7263D",
   "CHERRY COCONUT GUAVA STRAWBERRY PINEAPPLE AVOCADO RAISIN BLUEBERRY"),
 S("3", "snowman-word-scramble-for-kids", "scramble", "kids", "Snowman Word Scramble for Kids", "building a snowman", "#2F6FD1",
   "SCARF BUTTON FROSTY MELT SNOWBALL FREEZE CHILLY WOOLLY GLOVES SNOWFLAKE"),
 S("3", "pets-word-search-for-kids", "search", "kids", "Pets Word Search for Kids", "pets", "#E07A00",
   "DOG CAT FISH BIRD HAMSTER RABBIT TURTLE PUPPY KITTEN MOUSE"),
 # account 4
 S("4", "baking-day-large-print-word-search", "search", "large", "Baking Day Large Print Word Search", "baking", "#B5651D",
   "FLOUR SUGAR BUTTER EGGS YEAST DOUGH OVEN MUFFIN SCONE PIE CAKE CINNAMON"),
 S("4", "knitting-and-crafts-large-print-word-search", "search", "large", "Knitting and Crafts Large Print Word Search", "knitting and crafts", "#B5338A",
   "YARN NEEDLE WOOL STITCH PATTERN SCARF QUILT THREAD BUTTON CROCHET FABRIC SEWING"),
 S("4", "tea-time-large-print-word-search", "search", "large", "Tea Time Large Print Word Search", "tea time", "#1E7B4F",
   "TEAPOT SCONES BISCUIT SAUCER CUP MILK LEMON HONEY CAKE JAM CREAM SANDWICH"),
 S("4", "card-games-large-print-word-search", "search", "large", "Card Games Large Print Word Search", "card games", "#C8102E",
   "POKER RUMMY BRIDGE HEARTS SNAP SOLITAIRE CANASTA ACE KING QUEEN JACK JOKER"),
 S("4", "fishing-trip-large-print-word-search", "search", "large", "Fishing Trip Large Print Word Search", "fishing", "#0E7C9B",
   "ROD REEL BAIT HOOK LAKE BOAT TROUT SALMON NET CAST LINE TACKLE"),
 S("4", "valentines-day-large-print-word-search", "search", "large", "Valentine's Day Large Print Word Search", "Valentine's Day", "#D7263D",
   "HEART ROSES CHOCOLATE CUPID LOVE CARD KISS HUG DARLING SWEET ROMANCE DATE"),
 S("4", "dinosaur-word-search-for-kids", "search", "kids", "Dinosaur Word Search for Kids", "dinosaurs", "#4D7C0F",
   "DINOSAUR FOSSIL BONES EGG CLAW TAIL ROAR TEETH HERD SPIKES"),
 S("4", "zoo-animals-word-search-for-kids", "search", "kids", "Zoo Animals Word Search for Kids", "zoo animals", "#E07A00",
   "LION TIGER ZEBRA MONKEY GIRAFFE PANDA HIPPO BEAR CAMEL ELEPHANT"),
 S("4", "things-that-go-word-search-for-kids", "search", "kids", "Things That Go Word Search for Kids", "transport", "#2F6FD1",
   "CAR BUS TRAIN PLANE BOAT TRUCK BIKE ROCKET TAXI SHIP"),
 S("4", "colors-word-scramble-for-kids", "scramble", "kids", "Colors Word Scramble for Kids", "colors", "#6A3FB5",
   "YELLOW PINK BROWN BLACK VIOLET GOLD INDIGO BEIGE"),
 S("4", "vegetables-word-scramble-for-kids", "scramble", "kids", "Vegetables Word Scramble for Kids", "vegetables", "#1E7B4F",
   "POTATO CORN TOMATO LETTUCE CABBAGE BROCCOLI SPINACH PUMPKIN GARLIC CELERY"),
 S("4", "valentines-word-search-for-kids", "search", "kids", "Valentine's Word Search for Kids", "Valentine's Day", "#D7263D",
   "HEART LOVE CARD HUG KISS ROSE CANDY CUPID FRIEND RED"),
 # account 5
 S("5", "snowy-day-large-print-word-search", "search", "large", "Snowy Day Large Print Word Search", "a snowy day", "#2F6FD1",
   "SNOW SLED SHOVEL BOOTS GLOVES HAT CHILL FLURRY DRIFT ICE SKATES WHITE"),
 S("5", "breakfast-large-print-word-search", "search", "large", "Breakfast Table Large Print Word Search", "breakfast", "#E07A00",
   "TOAST EGGS BACON CEREAL JAM PORRIDGE PANCAKE WAFFLE JUICE COFFEE MUFFIN HONEY"),
 S("5", "board-games-large-print-word-search", "search", "large", "Classic Board Games Large Print Word Search", "board games", "#3D348B",
   "CHESS CHECKERS DOMINOES BACKGAMMON DICE BOARD PAWN KNIGHT BISHOP ROOK QUEEN KING"),
 S("5", "countryside-walk-large-print-word-search", "search", "large", "Countryside Walk Large Print Word Search", "the countryside", "#4D7C0F",
   "MEADOW HEDGE STREAM BRIDGE STILE FIELD BARN COTTAGE WOODS PATH HILL BREEZE"),
 S("5", "musical-instruments-large-print-word-search", "search", "large", "Musical Instruments Large Print Word Search", "musical instruments", "#8B4513",
   "PIANO VIOLIN GUITAR CELLO FLUTE HARP DRUM TRUMPET ORGAN BANJO OBOE TUBA"),
 S("5", "weather-large-print-word-search", "search", "large", "Weather Large Print Word Search", "the weather", "#0E7C9B",
   "SUNNY CLOUDY DRIZZLE THUNDER STORM FOG BREEZE HAIL SLEET RAINBOW FROST MIST"),
 S("5", "bugs-word-search-for-kids", "search", "kids", "Bugs Word Search for Kids", "bugs", "#4D7C0F",
   "ANT WASP FLY MOTH LADYBUG SPIDER WORM BEETLE SNAIL CRICKET"),
 S("5", "weather-word-search-for-kids", "search", "kids", "Weather Word Search for Kids", "the weather", "#0E7C9B",
   "SUN SLEET SNOW WIND CLOUD STORM FOG RAINBOW HAIL ICE"),
 S("5", "school-supplies-word-search-for-kids", "search", "kids", "School Supplies Word Search for Kids", "school supplies", "#E07A00",
   "SCISSORS PENCIL RULER BOOK DESK BAG GLUE PAPER CRAYON ERASER"),
 S("5", "body-parts-word-scramble-for-kids", "scramble", "kids", "Body Parts Word Scramble for Kids", "the body", "#D7263D",
   "HAND FOOT MOUTH TOOTH SHOULDER ANKLE NECK THUMB HAIR BELLY"),
 S("5", "shapes-word-scramble-for-kids", "scramble", "kids", "Shapes Word Scramble for Kids", "shapes", "#6A3FB5",
   "SQUARE OVAL DIAMOND CUBE OCTAGON HEXAGON PENTAGON CYLINDER PYRAMID ARROW"),
 S("5", "new-year-word-search-for-kids", "search", "kids", "New Year Word Search for Kids", "New Year", "#3D348B",
   "PARTY HATS CLOCK MIDNIGHT CHEER CONFETTI BALLOON SPARKLE NEW YEAR"),
]

# ------------------------------------------------------------------ Lingoezy quizzes (36 false friends not posted before)
NAMES = {"es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese", "it": "Italian"}
def lingo_free():
    used = set()
    for f in glob.glob(str(pathlib.Path(__file__).parent / "*.py")):
        used |= set(re.findall(r'lingo\("(\w\w)", "([^"(]+?)[ "(]', open(f).read()))
    posts = json.load(open(SITE / "src" / "posts.json"))
    said = {m.lower() for p in posts if p.get("game") == "lingoezy" for m in re.findall(r'say "([^"(]+?)[ "(]', p["caption"])}
    out = []
    for lang in ("es", "fr", "it", "de", "pt"):
        for en, ans, trap, trap_en in g.FF[lang]:
            if (lang, en) in used or en.lower() in said or len(en) > 16: continue
            out.append((lang, en, ans, trap, trap_en))
    rnd = random.Random(11); rnd.shuffle(out)
    return out

def lingo_pin(lang, en, ans, trap, trap_en, seed):
    look = [w for _, w, _ in g.lingo_lookalikes(trap, lang, {ans, trap}, {en, trap_en})][:2]
    opts = [ans, trap] + look
    random.Random(seed).shuffle(opts)
    g.lingo_answer(lang, en, opts)                   # checks the question is fair (one right answer, the trap is there)
    return dict(game="lingoezy", lang=lang, en=en, options=opts, vis=d.lingo_card(f"English → {NAMES[lang]}", en, opts))

# ------------------------------------------------------------------ Pin designs: one look per account (500x750 CSS px, saved at 2x)
PIN_CSS = f"""{d.FONT}{d.VIS_CSS}*{{box-sizing:border-box}}html,body{{margin:0}}
.p{{width:500px;height:750px;position:relative;overflow:hidden;font-family:"Libre Franklin",sans-serif}}
.p .lab{{display:inline-block;font:800 13px/1 "Libre Franklin";letter-spacing:.14em;text-transform:uppercase;padding:9px 13px;border-radius:999px}}
.p h1{{margin:14px 0 6px;font:700 42px/1.04 "Zilla Slab",serif;letter-spacing:-.01em}}
.p .sub{{margin:0;font:500 18px/1.35 "Libre Franklin"}}
.p .box{{position:absolute;left:30px;right:30px;top:var(--top);bottom:118px;display:grid;place-items:center}}
.p .cta{{position:absolute;left:30px;right:30px;bottom:30px;text-align:center}}
.p .cta b{{display:block;font:800 22px/1.15 "Libre Franklin"}}
.p .cta span{{display:block;margin-top:7px;font:600 15px/1 "Libre Franklin";opacity:.85}}
/* account 3: sunny */
.sun{{background:#FFF4D6;color:#1D1D1D;padding:32px 30px}}
.sun .lab{{background:#E8590C;color:#fff}}
.sun .box{{background:#fff;border-radius:22px;box-shadow:0 10px 28px rgba(160,80,0,.18);padding:18px}}
.sun .cta b{{background:#E8590C;color:#fff;border-radius:999px;padding:15px 18px}}
/* account 4: navy */
.navy{{background:#14213D;color:#fff;padding:34px 30px}}
.navy .lab{{border:2px solid #FCA311;color:#FCA311}}
.navy h1{{color:#fff}} .navy .sub{{color:#D9DEE8}}
.navy .box{{background:#fff;border-radius:14px;padding:18px;border-bottom:8px solid #FCA311}}
.navy .cta b{{color:#FCA311}}
/* account 5: notebook paper */
.paper{{background:#FBFBF7 repeating-linear-gradient(#FBFBF7 0 33px,#DCE6F2 33px 34px);color:#1D1D1D;padding:34px 30px 30px 52px}}
.paper:before{{content:"";position:absolute;left:36px;top:0;bottom:0;width:2px;background:#E8A0A0}}
.paper .lab{{background:#2B9348;color:#fff;border-radius:6px}}
.paper h1{{font:800 38px/1.08 "Libre Franklin";text-transform:none}}
.paper .box{{left:52px;background:#fff;border:2.5px solid #1D1D1D;border-radius:8px;padding:16px;box-shadow:6px 6px 0 #1D1D1D}}
.paper .cta{{left:52px}}
.paper .cta b{{display:inline-block;background:#1D1D1D;color:#fff;border-radius:8px;padding:14px 20px}}
"""
CTA_LINGO = {"sun": "Play a new quiz every day", "navy": "A new quiz every day", "paper": "Try today's quiz free"}
CTA_LADDER = {"sun": "Can you do it in {n} moves?", "navy": "Solve it in {n} moves", "paper": "{n} moves. Can you beat it?"}

def ladder_html(style, a, b, n, vis):
    sub = {"sun": "Change one letter at a time. Every step must be a real word.",
           "navy": "One letter at a time, real words only. How fast can you climb?",
           "paper": "Swap one letter per step and keep every step a real word."}[style]
    lab = {"sun": "Word ladder", "navy": "Brain teaser", "paper": "Daily word game"}[style]
    return (f'<div class="p {style}" style="--top:228px"><span class="lab">{lab}</span><h1>Turn {a.upper()} into {b.upper()}</h1>'
            f'<p class="sub">{sub}</p><div class="box"><div class="z">{vis}</div></div>'
            f'<div class="cta"><b>{CTA_LADDER[style].format(n=n)}</b><span>Tap to play it free &middot; bgameworld.com</span></div></div>')

def lingo_html(style, q):
    lang = NAMES[q["lang"]]
    lab = {"sun": f"{lang} quiz", "navy": "False friends", "paper": f"Learn {lang}"}[style]
    h = {"sun": f"How do you say “{q['en']}” in {lang}?", "navy": f"“{q['en'].capitalize()}” in {lang}?",
         "paper": f"Which one means “{q['en']}”?"}[style]
    sub = {"sun": "Careful: one of these looks right but means something else.", "navy": "One answer is a trap. Can you spot the real one?",
           "paper": f"Four {lang} words. Only one is right, and one is a famous trap."}[style]
    return (f'<div class="p {style}" style="--top:260px"><span class="lab">{E(lab)}</span><h1>{E(h)}</h1><p class="sub">{E(sub)}</p>'
            f'<div class="box"><div class="z">{q["vis"]}</div></div>'
            f'<div class="cta"><b>{CTA_LINGO[style]}</b><span>Tap to play Lingoezy free &middot; bgameworld.com</span></div></div>')

# printable Pins: the same two layouts as account 2, restyled per account
PR_CSS = """
.pin.s3.a{background:#FFF4D6;color:#1D1D1D}.pin.s3.a .lab{background:var(--c);color:#fff}.pin.s3.a img{transform:rotate(2deg)}
.pin.s3.a .url{background:var(--c);color:#fff}.pin.s3.b{background:#FFF4D6}.pin.s3.b .top{border-radius:0 0 26px 26px}
.pin.s3.b .bot span{background:var(--c)}
.pin.s4.a{background:#14213D}.pin.s4.a .lab{background:transparent;border:2px solid #FCA311;color:#FCA311}
.pin.s4.a .url{background:#FCA311;color:#14213D}.pin.s4.b{background:#14213D}.pin.s4.b .top{background:transparent;border-bottom:4px solid #FCA311}
.pin.s4.b .bot span{background:#FCA311;color:#14213D}.pin.s4.b .bot small{color:#D9DEE8}
.pin.s5.a{background:#FBFBF7 repeating-linear-gradient(#FBFBF7 0 33px,#DCE6F2 33px 34px);color:#1D1D1D}
.pin.s5.a .lab{background:#2B9348;color:#fff;border-radius:6px}.pin.s5.a h1{font:800 40px/1.06 "Libre Franklin";color:#1D1D1D}
.pin.s5.a img{transform:none;border:2.5px solid #1D1D1D;box-shadow:7px 7px 0 #1D1D1D}.pin.s5.a .url{background:#1D1D1D;color:#fff}
.pin.s5.b{background:#FBFBF7 repeating-linear-gradient(#FBFBF7 0 33px,#DCE6F2 33px 34px)}.pin.s5.b .top{background:transparent;color:#1D1D1D;border-bottom:5px solid var(--c)}
.pin.s5.b .top b{font:800 34px/1.08 "Libre Franklin"}.pin.s5.b .crop{border:2.5px solid #1D1D1D;box-shadow:6px 6px 0 #1D1D1D;border-radius:6px}
.pin.s5.b .bot span{border-radius:8px}
"""

def install_printables():
    """Adds the 36 sheets to printables.py's list, gives their Pins the account's look, and stops printables.main()
    from rewriting account 2's schedule (src/printpins.json)."""
    known = {p["slug"] for p in pr.P}
    pr.P += [s for s in SHEETS if s["slug"] not in known]
    pr.PIN_CSS = pr.PIN_CSS + PR_CSS
    a0, b0 = pr.pin_a, pr.pin_b
    pr.pin_a = lambda p: a0(p).replace('class="pin a"', f'class="pin a s{p["acct"]}"', 1) if p.get("acct") else a0(p)
    pr.pin_b = lambda p, crop: b0(p, crop).replace('class="pin b"', f'class="pin b s{p["acct"]}"', 1) if p.get("acct") else b0(p, crop)
    pr.pins = lambda: None

# ------------------------------------------------------------------ titles, descriptions, links
def utm(acct, pid): return f"utm_source=pinterest&utm_medium=social&utm_campaign=pinterest-{acct}&utm_content={pid}"

def ladder_row(acct, pid, a, b, n):
    A, B = a.upper(), b.upper()
    title = {"3": f"Word Ladder Puzzle: Turn {A} into {B} in {n} Moves", "4": f"Can You Change {A} to {B} in {n} Moves? Word Ladder Brain Teaser",
             "5": f"{A} to {B}: Word Ladder Puzzle ({n} Moves)"}[acct]
    desc = {"3": f"Change one letter at a time to turn {A} into {B}. Every step must be a real word, and it can be done in {n} moves. Tap the Pin to play this exact ladder free at BGameWorld, no download. Word ladder puzzle, brain teaser, word game for adults and kids.",
            "4": f"A quick brain teaser: get from {A} to {B} by changing one letter at a time, using real words only. The best route is {n} moves. Tap to play this ladder free online, no app needed. Word puzzle, brain game for adults, vocabulary game.",
            "5": f"Start at {A}, finish at {B}. Swap one letter per step and keep every step a real word: {n} moves is the record. Tap the Pin to try this exact word ladder free at BGameWorld. Daily word game, word puzzle, fun brain exercise."}[acct]
    link = f"{d.game('ladder')['url']}/?from={a}&to={b}&{utm(acct, pid)}"
    return title, desc, link

def lingo_row(acct, pid, q):
    lang, en = NAMES[q["lang"]], q["en"]
    title = {"3": f"{lang} False Friends Quiz: How Do You Say “{en}”?", "4": f"Do You Know the {lang} Word for “{en}”? It's Not What You Think",
             "5": f"{lang} Vocabulary Quiz: “{en}” (Don't Fall for the Trap)"}[acct]
    desc = {"3": f"Which word means “{en}” in {lang}? One of the four looks right but means something else. Tap to play Lingoezy free at BGameWorld, a daily translation quiz for language learners. {lang} vocabulary, false friends, language learning.",
            "4": f"False friends trip up every {lang} learner. Can you pick the real {lang} word for “{en}”? Tap to play the free daily Lingoezy quiz, no download. {lang} words, vocabulary practice, learn {lang}.",
            "5": f"Four {lang} words, one right answer, one classic trap. Do you know how to say “{en}”? Tap the Pin to play Lingoezy free at BGameWorld. {lang} for beginners, vocabulary quiz, language learning game."}[acct]
    return title[:100], desc, f"{d.game('lingoezy')['url']}/?{utm(acct, pid)}"

def sheet_row(acct, p, v):
    n, t = p["count"], p["title"]
    verb = "Find All" if p["kind"] == "search" else "Unscramble All"
    title = {("3", "a"): f"{t}: Free Printable PDF with Answers", ("3", "b"): f"{t}: {verb} {n} Words (Free Printable)",
             ("4", "a"): f"Free {t} Printable (Answer Key Included)", ("4", "b"): f"{t} Puzzle: {n} Words, Free PDF",
             ("5", "a"): f"Printable {t} + Answer Key, Free Download", ("5", "b"): f"Can You {verb} {n} Words? {t} Printable"}[(acct, v)]
    who = {"kids": "Great for kids, classrooms and rainy days.", "large": "Big, easy-to-read letters for adults and seniors."}[p["level"]]
    what = "word search" if p["kind"] == "search" else "word scramble"
    desc = (f"A free printable {pr.fix_case(p['theme'])} {what} with {n} words and the answer key on page 2. {who} "
            f"Print the PDF at home, or play online free at BGameWorld. Printable {what}, free puzzle, activity sheet.")
    pid = f"p{acct}-{p['slug']}-{v}"
    return title[:100], desc[:500], f"{pr.HOST}/{p['slug']}/?{utm(acct, pid)}", pid

# ------------------------------------------------------------------ build
def plan():
    lad = [(a, b, len(g.ladder_path(a, b)) - 1) for a, b in LADDERS]
    assert len(lad) == 72 and len(set(LADDERS)) == 72 and all(3 <= n <= 6 for *_, n in lad)
    qs = lingo_free()[:36]
    assert len(qs) == 36
    out = {}
    for k, acct in enumerate(ACCTS):
        L = lad[k::3]
        Q = [lingo_pin(*x, seed=900 + 3 * i + k) for i, x in enumerate(qs[k::3])]
        sheets = [s for s in SHEETS if s["acct"] == acct]
        out[acct] = dict(ladders=L, quizzes=Q, sheets=sheets)
    return out

def fit(pg):
    """Scales the puzzle to fill its box without spilling."""
    return pg.evaluate("""() => { const b = document.querySelector('.box'), z = document.querySelector('.z');
        const p = document.querySelector('.p'), s = document.querySelector('.sub');
        b.style.top = Math.max(s.getBoundingClientRect().bottom - p.getBoundingClientRect().top + 22, 200) + 'px';   // just under the text
        const cs = getComputedStyle(b), bw = b.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
              bh = b.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
        z.style.zoom = 1; const r = z.getBoundingClientRect(); const k = Math.min(bw / r.width, bh / r.height, 1.25);
        z.style.zoom = k; const h = document.querySelector('h1').getBoundingClientRect();
        return {k: Math.round(k * 100) / 100, h1: Math.round(h.height), clash: h.bottom > b.getBoundingClientRect().top - 6}; }""")

def render_pins(P, draw=True):
    """Draws each ladder and quiz Pin (draw=False only rebuilds their rows, e.g. to re-date the CSVs)."""
    rows = {a: [] for a in ACCTS}
    tmp = pathlib.Path(tempfile.mkdtemp())
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 500, "height": 750}, device_scale_factor=2)
        def shot(html, path):
            if not draw: return
            f = tmp / "p.html"; f.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{PIN_CSS}</style></head><body>{html}</body></html>')
            pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(80)
            r = fit(pg); assert not r["clash"] and r["k"] >= .55 and r["h1"] <= 150, (path.name, r)
            path.parent.mkdir(parents=True, exist_ok=True); pg.locator(".p").screenshot(path=str(path), type="jpeg", quality=88)
        for acct, c in P.items():
            st = ACCTS[acct]["style"]
            for i, (a, b_, n) in enumerate(c["ladders"], 1):
                pid = f"p{acct}-lad-{i:02d}"; vis = nov.ladder(a, b_, "")["vis"]
                shot(ladder_html(st, a, b_, n, vis), IMG / acct / f"{pid}.jpg")
                t, dsc, link = ladder_row(acct, pid, a, b_, n)
                rows[acct].append(dict(kind="ladder", id=pid, title=t, desc=dsc, link=link, board=ACCTS[acct]["boards"]["ladder"],
                                       media=f"https://bgameworld.com/social/pinx/{acct}/{pid}.jpg", kw=f"word ladder, word ladder puzzle, brain teaser, word game, {a} to {b_}"))
            for i, q in enumerate(c["quizzes"], 1):
                pid = f"p{acct}-lingo-{i:02d}"
                shot(lingo_html(st, q), IMG / acct / f"{pid}.jpg")
                t, dsc, link = lingo_row(acct, pid, q)
                lang = NAMES[q["lang"]].lower()
                rows[acct].append(dict(kind="lingo", id=pid, title=t, desc=dsc, link=link, board=ACCTS[acct]["boards"]["lingo"],
                                       media=f"https://bgameworld.com/social/pinx/{acct}/{pid}.jpg", kw=f"learn {lang}, {lang} vocabulary, false friends, {lang} quiz, language learning"))
        b.close()
    shutil.rmtree(tmp)
    return rows

def schedule(acct, rows, sheets):
    """2 a day: L ladder, P printable, Q quiz in the pattern L P L Q P (12 times). Printables: a designs first, then b,
    New Year sheets mid-way and Valentine's sheets last."""
    big = [p for p in sheets if p["level"] != "kids"]; kid = [p for p in sheets if p["level"] == "kids"]
    mixed = [p for pair in zip(big, kid) for p in pair]                     # large print and kids take turns
    def is_(p, k): return k in p["slug"]
    plain = [p for p in mixed if not is_(p, "new-year") and not is_(p, "valentine")]
    order_p = [(p, "a") for p in plain] + [(p, "b") for p in plain]
    ny = [p for p in mixed if is_(p, "new-year")]
    for p in ny:                                                             # New Year: about 28 Dec and 31 Dec
        order_p.insert(10, (p, "a")); order_p.insert(13, (p, "b"))
    vd = [p for p in mixed if is_(p, "valentine")]                           # Valentine's: last, in January
    order_p += [(p, "a") for p in vd] + [(p, "b") for p in vd]
    prints = []
    for p, v in order_p:
        t, dsc, link, pid = sheet_row(acct, p, v)
        board = ACCTS[acct]["boards"]["kids" if p["level"] == "kids" else "large"]
        kind = "word search" if p["kind"] == "search" else "word scramble"
        kw = f"printable {kind}, free printable, {pr.fix_case(p['theme'])} {kind}, " + ("kids activity, classroom" if p["level"] == "kids" else "large print puzzles, puzzles for seniors")
        prints.append(dict(kind="sheet", id=pid, title=t, desc=dsc, link=link, board=board, media=f"{pr.HOST}/pins/{p['slug']}-{v}.jpg", kw=kw))
    L = [r for r in rows if r["kind"] == "ladder"]; Q = [r for r in rows if r["kind"] == "lingo"]
    seq = []
    for _ in range(12):
        seq += [L.pop(0), prints.pop(0), L.pop(0), Q.pop(0), prints.pop(0)]
    assert not L and not Q and not prints and len(seq) == 60
    times = [dt.datetime.combine(START + dt.timedelta(days=i // 2), dt.time(ACCTS[acct]["hours"][i % 2])) for i in range(60)]
    return [dict(r, at=t) for r, t in zip(seq, times)]

def write_csv(acct, seq):
    OUTDIR.mkdir(parents=True, exist_ok=True)
    path = OUTDIR / f"BGameWorld-Pinterest-{acct}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=pr.CSV_COLS); w.writeheader()
        for r in seq:
            assert len(r["title"]) <= 100 and len(r["desc"]) <= 500, r["id"]
            w.writerow({"Title": r["title"], "Media URL": r["media"], "Pinterest board": r["board"], "Thumbnail": "", "Description": r["desc"],
                        "Link": r["link"], "Publish date": r["at"].strftime("%Y-%m-%dT%H:%M:00"), "Keywords": r["kw"]})
    return path

def main():
    install_printables()
    P = plan()
    pr.main()                                          # sheets, PDFs, pages, Pins for all printables (account 2's schedule untouched)
    rows = render_pins(P)
    for p in SHEETS: p["count"] = next(x for x in pr.P if x["slug"] == p["slug"])["count"]
    allrows = []
    for acct in ACCTS:
        seq = schedule(acct, rows[acct], P[acct]["sheets"])
        print(write_csv(acct, seq), len(seq), seq[0]["at"], "->", seq[-1]["at"])
        allrows += seq
    medias = [r["media"] for r in allrows]; titles = [r["title"] for r in allrows]
    assert len(set(medias)) == len(medias) == 180 and len(set(titles)) == 180, "a Pin repeats"
    (OUTDIR / "pins.json").write_text(json.dumps([{k: (v.isoformat() if k == "at" else v) for k, v in r.items()} for r in allrows], indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
