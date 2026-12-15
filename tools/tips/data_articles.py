"""Data-driven tip articles, written from numbers we worked out from the games themselves.

Run from the repository root:  python3 tools/tips/data_articles.py
Writes tips/<slug>/index.html for each article below, and adds any that are new to the top of the
list on tips/index.html (and its schema) and to sitemap.xml. Re-running only rewrites the article pages.

Numbers (December 2026):
- Wordezy Ladder: the CORE_4 and VALID_4 lists in the wordezy-ladder repo, joined by one-letter changes;
  daily pars from getDailyPuzzle() for every day of 2026.
- Sortezy: 30 random deals per colour count (two empty tubes) through the game's own solver (best of its
  three weighted searches); "stuck" is 60 random non-repeating plays per deal. Dailies and levels from
  getDailyPuzzle() / getLevel().
- Wordezy Scramble: ANSWERS_BY_LENGTH and ALSO_ACCEPTED in the Wordezy-Scramble repo; 2026 dailies.
"""
import html
import json
import os
import re

SITE = "https://bgameworld.com"
TEMPLATE = open("tips/we-counted-the-letters-in-623-five-letter-answers/index.html", encoding="utf-8").read()
HEAD_STYLE = re.search(r"<style>.*</style>", TEMPLATE, re.S).group(0)   # both style blocks, tables included
TOP = re.search(r'  <div class="top">.*?</div>', TEMPLATE, re.S).group(0)
FOOTER = re.search(r"  <footer>.*?</footer>", TEMPLATE, re.S).group(0)
ADS = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3551074498139485" crossorigin="anonymous"></script>'
e = html.escape

ARTICLES = [
    {
        "slug": "we-mapped-every-four-letter-word-ladder",
        "date": "2026-12-07", "date_text": "7 December 2026",
        "title": "We mapped every four-letter word ladder: the hubs, the dead ends and the longest climb",
        "desc": "We joined all 1,139 everyday four-letter words in Wordezy Ladder by one-letter changes. Here are the busiest words, the dead ends, and the longest ladder in the game.",
        "lede": "A word ladder is a route through a network: every word is a stop, and two stops are joined when they differ by one letter. We built that network for every everyday four-letter word in Wordezy Ladder and measured it. The numbers explain why some ladders feel easy, why others force your hand, and which words to head for when you are stuck.",
        "game": ("Wordezy Ladder", "https://bgameworld.com/play/wordezy-ladder/", "/games/wordezy-ladder/"),
        "body": """
<h2>What we measured</h2>
<p>Wordezy Ladder accepts 1,768 four-letter words as steps. Its routes, par and hints use a smaller list of 1,139 everyday words, so that the shortest route never depends on a word most players have never seen. We took those 1,139 words and joined every pair that differs by exactly one letter in the same position, such as COLD and CORD. Then we asked simple questions of the result: how many neighbours does each word have, how far apart are words on average, and which words sit at the edges.</p>

<h2>Everything connects</h2>
<p>The first finding is reassuring. All 1,139 everyday words form one connected network: from any of them you can reach any other. The average word has 6.2 neighbours, and the average shortest route between two words picked at random is 6.1 moves.</p>
<p>Daily ladders sit right around that average. Across every daily ladder of 2026, par was 4 moves on 105 days, 5 moves on 160 days and 6 moves on 100 days, starting from 284 different words.</p>

<h2>The hubs</h2>
<p>A few words are joined to far more words than the rest. These are the busiest:</p>
<table>
  <thead><tr><th>Word</th><th>Neighbours</th><th>Some of them</th></tr></thead>
  <tbody>
    <tr><td>CARE</td><td>20</td><td>bare, dare, core, cure, cafe, cake, case, card, cart</td></tr>
    <tr><td>BEAR</td><td>17</td><td>dear, fear, year, boar, beer, beak, beat</td></tr>
    <tr><td>CAME</td><td>17</td><td>game, name, come, cage, cave, camp</td></tr>
    <tr><td>CAKE</td><td>16</td><td>bake, lake, make, take, cage, cane, cave</td></tr>
    <tr><td>LINE</td><td>16</td><td>fine, mine, wine, lane, lone, life, like, link</td></tr>
    <tr><td>MALE</td><td>16</td><td>pale, sale, mile, mole, made, make, mall</td></tr>
    <tr><td>WINE</td><td>16</td><td>fine, line, wide, wife, wire, wise, wind, wing</td></tr>
    <tr><td>BEAT, CORE, HALL, HARE, HEAR</td><td>15 each</td><td></td></tr>
  </tbody>
</table>
<p>The hubs share a shape: a common vowel pattern in the middle with an ending that many first letters can wear. The biggest families of words that differ only in their first letter are:</p>
<ul>
  <li><strong>-EAR:</strong> 11 words (bear, dear, fear, gear, hear, near, pear, rear, tear, wear, year)</li>
  <li><strong>-AIL, -AKE and -ENT:</strong> 9 words each</li>
  <li><strong>-ALL, -ANG, -ELL and -EST:</strong> 8 words each</li>
</ul>

<h2>Which letter to change</h2>
<p>Not every position is equally useful. Of all the one-letter links in the network, 47.5% come from changing the first letter. Changing the third letter gives 20.7% and the fourth 20.4%. The second letter gives only 11.5%, because in most four-letter words it is a vowel held in place by the letters around it.</p>
<p>So when a ladder stalls, try every first letter before anything else. It is where almost half of all the moves live.</p>

<h2>Dead ends and islands</h2>
<p>At the other end of the scale, 75 everyday words have exactly one neighbour. A few examples:</p>
<table>
  <thead><tr><th>Word</th><th>Its only neighbour</th></tr></thead>
  <tbody>
    <tr><td>CHEF</td><td>CHEW</td></tr>
    <tr><td>CITY</td><td>PITY</td></tr>
    <tr><td>JOIN</td><td>COIN</td></tr>
    <tr><td>QUIZ</td><td>QUIT</td></tr>
    <tr><td>FROG</td><td>FROM</td></tr>
    <tr><td>POEM</td><td>POET</td></tr>
    <tr><td>RUIN</td><td>RAIN</td></tr>
    <tr><td>SODA</td><td>SOFA</td></tr>
  </tbody>
</table>
<p>If a ladder starts on one of these words, your first move is decided for you. If it ends on one, your last move is: to reach POEM you must come from POET, so the real puzzle is reaching POET.</p>
<p>The wider list of 1,768 accepted words goes further. 84 of them have no neighbour at all, among them AHOY, AQUA, ECHO, ENVY, EXAM, GURU and HYMN. You can type them, but no ladder can pass through them. A few words form tiny clubs that only link to each other: AMEN, OMEN, OPEN, OVEN, OXEN, EVEN, OVER and EVER belong to one; ALSO, ALTO and AUTO another; EDIT, EMIT and EXIT a third. That is why words like these never appear as a start or a target.</p>

<h2>The longest climb</h2>
<p>The two everyday words that are farthest apart are ODDS and CHUM, 16 moves from each other:</p>
<p><strong>ODDS &rarr; ADDS &rarr; AIDS &rarr; AIDE &rarr; RIDE &rarr; RODE &rarr; CODE &rarr; CORE &rarr; CORN &rarr; COIN &rarr; CHIN &rarr; THIN &rarr; THIS &rarr; THUS &rarr; THUG &rarr; CHUG &rarr; CHUM</strong></p>
<p>It is no accident that both ends are dead ends: ODDS only connects to ADDS, and CHUM only to CHUG. Long ladders usually start or finish somewhere poorly connected and have to travel to the busy middle of the network and back out again.</p>

<h2>Why the daily ladder is four letters</h2>
<p>We ran the same measurements on Wordezy Ladder's 964 everyday five-letter words. The difference is large. A five-letter word has only 3.3 neighbours on average, the average distance between two words is 13.8 moves, and the longest shortest route is 33 moves, from WOMAN to COAST. Five-letter ladders between random words are often long slogs, which is why the shared daily ladder always uses four letters.</p>

<h2>What this means when you play</h2>
<ul>
  <li><strong>Head for a hub.</strong> If you cannot see a route, move towards a busy family such as -ARE, -EAR, -AKE or -ALL. From there almost everything is a few moves away.</li>
  <li><strong>Change the first letter first.</strong> Nearly half of all possible moves are first-letter changes.</li>
  <li><strong>Use a vowel to switch families.</strong> When the frame is wrong, swapping the vowel (BEAT to BOAT, HALL to HILL) moves you into a different family of endings.</li>
  <li><strong>Work backwards from a dead end.</strong> If the target has only one neighbour, that neighbour is your real target.</li>
</ul>
<p>For the history of the puzzle and more strategy, read <a href="/tips/word-ladder-puzzles-history-and-strategy/">word ladders: where they came from and how to solve them</a>.</p>
""",
    },
    {
        "slug": "how-hard-is-a-water-sort-puzzle",
        "date": "2026-12-07", "date_text": "7 December 2026",
        "title": "How hard is a water sort puzzle? We ran 180 shuffles through a solver",
        "desc": "We dealt random water sort puzzles from 4 to 12 colours and solved every one. More colours add moves, but the real difficulty is how often a shuffle traps you.",
        "lede": "Water sort puzzles look like they get harder because there is more to sort. That is only half the story. We dealt 180 random puzzles, solved each one with Sortezy's solver, and then let a simulated player pour at random. The number of moves grows steadily with each colour. The number of traps grows much faster.",
        "game": ("Sortezy", "https://bgameworld.com/play/sortezy/", "/games/sortezy/"),
        "body": """
<h2>How we tested it</h2>
<p>In Sortezy, as in most water sort games, every tube holds four units of liquid, each colour has four units, and there are two empty tubes to work with. You may pour the top colour of one tube onto the same colour, or into an empty tube, as long as there is room.</p>
<p>For each size from 4 colours to 12, we dealt 30 random shuffles, the way the game deals its own puzzles. For every shuffle we did two things:</p>
<ul>
  <li><strong>Solved it</strong> with the same search the game uses to check its puzzles, keeping the shortest solution it found.</li>
  <li><strong>Played it badly on purpose.</strong> A simulated player poured at random, 60 times per shuffle, never repeating a position and never emptying a finished tube. We counted how often that player ran out of legal pours before finishing.</li>
</ul>

<h2>The results</h2>
<table>
  <thead><tr><th>Colours</th><th>Shortest solution found (typical)</th><th>Range</th><th>Random play gets stuck</th></tr></thead>
  <tbody>
    <tr><td>4</td><td>12 pours</td><td>10 to 15</td><td>2% of the time</td></tr>
    <tr><td>6</td><td>20 pours</td><td>16 to 23</td><td>30%</td></tr>
    <tr><td>8</td><td>27 pours</td><td>23 to 30</td><td>63%</td></tr>
    <tr><td>10</td><td>33 pours</td><td>30 to 37</td><td>91%</td></tr>
    <tr><td>11</td><td>37 pours</td><td>34 to 43</td><td>94%</td></tr>
    <tr><td>12</td><td>40 pours</td><td>35 to 45</td><td>97%</td></tr>
  </tbody>
</table>
<p>Every one of the 180 shuffles could be solved. Two empty tubes are enough for a random deal of these sizes, so when you get stuck it is almost never the puzzle's fault.</p>

<h2>Moves grow slowly, traps grow fast</h2>
<p>Each extra colour adds only three or four pours to the best solution. A 12-colour puzzle needs roughly three times as many pours as a 4-colour one.</p>
<p>The trap rate tells a different story. With 4 colours, almost any sensible-looking sequence of pours works. By 8 colours, pouring at random fails nearly two times in three. At 11 or 12 colours it fails almost every time. Big puzzles are not just longer. They punish moves made without a plan.</p>

<h2>How Sortezy uses this</h2>
<p>Sortezy's numbered levels climb slowly so that the trap rate rises with your skill. Level 1 has 3 colours and a target of 6 pours. Level 8 has 6 colours and a target of 20. Level 30 has 9 colours and a target of 30. From level 31 the puzzles become mystery puzzles, where only the top colour of each tube shows until you uncover the rest, and by level 66 there are 12 colours.</p>
<p>Since 9 November 2026 the daily puzzle has used 11 colours with hidden colours. Each day the game deals ten solvable shuffles and keeps the hardest: the one where random play gets stuck most often, then the one with the longest solution. Over the first 29 of these dailies, the target ranged from 39 to 45 pours, with 42 the most typical. The target includes two spare pours for what you cannot see yet, and you have five undos.</p>

<h2>What this means when you play</h2>
<ul>
  <li><strong>Treat the empty tubes as your budget.</strong> Most stuck positions come from filling both empty tubes with colours that have nowhere to go next.</li>
  <li><strong>Do not pour just because you can.</strong> The random player in our test made only legal, non-repeating pours, and it still failed 94% of the time at 11 colours.</li>
  <li><strong>Count before you commit.</strong> A colour with units buried at the bottom of several tubes needs room to collect. Clear the tube with the fewest buried units first.</li>
  <li><strong>Undo early.</strong> A dead end is usually decided several pours before you notice it. If you sense trouble, step back two or three pours rather than one.</li>
</ul>
<p>For the basics of the logic, read our <a href="/tips/water-sort-puzzle-strategy-guide/">beginner's guide to water sort puzzles</a>.</p>
""",
    },
    {
        "slug": "scramble-answers-with-a-secret-second-word",
        "date": "2026-12-07", "date_text": "7 December 2026",
        "title": "TAKE or TEAK? The scramble answers with a secret second word",
        "desc": "About one in four of Wordezy Scramble's 2,250 answers can also be unscrambled into a rarer real word. Here is how the answers are chosen, and why the twins are accepted.",
        "lede": "Unscramble KTAE and most people say TAKE. A few say TEAK, and they are right too. We went through all 2,250 answers in Wordezy Scramble to see how often a scramble has a second correct answer, and what the game does about it.",
        "game": ("Wordezy Scramble", "https://bgameworld.com/play/wordezy-scramble/", "/games/wordezy-scramble/"),
        "body": """
<h2>How the answers are chosen</h2>
<p>Each day Wordezy Scramble gives you five words: one each of 4, 5, 6, 7 and 8 letters. They come from a list of 2,250 common English words: 400 of four letters, 500 of five, 500 of six, 450 of seven and 400 of eight.</p>
<p>One rule shapes that list more than any other. A word only becomes an answer if its letters spell no other common word. Pairs like STARE and TEARS, LISTEN and SILENT, EARTH and HEART, NIGHT and THING, LEMON and MELON, or BELOW and ELBOW are never used, because two players could both be right and still disagree. In a race against the clock, an answer has to be the obvious one.</p>

<h2>One answer in four has a rarer twin</h2>
<p>Common words with no common anagram can still have uncommon ones. Of the 2,250 answers, 546 (about 24%) can also be unscrambled into a rarer real word. The game accepts those too, so a player who finds TEAK is never told they are wrong.</p>
<table>
  <thead><tr><th>Length</th><th>Answers</th><th>With a rarer twin</th><th>Share</th></tr></thead>
  <tbody>
    <tr><td>4 letters</td><td>400</td><td>117</td><td>29%</td></tr>
    <tr><td>5 letters</td><td>500</td><td>152</td><td>30%</td></tr>
    <tr><td>6 letters</td><td>500</td><td>133</td><td>27%</td></tr>
    <tr><td>7 letters</td><td>450</td><td>88</td><td>20%</td></tr>
    <tr><td>8 letters</td><td>400</td><td>56</td><td>14%</td></tr>
  </tbody>
</table>
<p>Twins get rarer as words get longer. A longer word uses a more particular set of letters, and fewer other words can be built from exactly that set.</p>

<h2>Some of our favourite twins</h2>
<ul>
  <li><strong>TAKE</strong> and TEAK; <strong>ROOM</strong> and MOOR; <strong>LOVE</strong> and VOLE</li>
  <li><strong>TODAY</strong> and TOADY; <strong>FOUND</strong> and FONDU; <strong>ALONE</strong> and ANOLE (a small lizard)</li>
  <li><strong>MINUTE</strong> and MINUET; <strong>STREET</strong> and TESTER, SETTER and RETEST</li>
  <li><strong>PERFECT</strong> and PREFECT; <strong>WORRIED</strong> and WORDIER; <strong>GENERAL</strong> and ENLARGE</li>
  <li><strong>DIRECTOR</strong> and CREDITOR; <strong>ARRESTED</strong> and SERRATED; <strong>MINISTER</strong> and INTERIMS</li>
  <li><strong>SERGEANT</strong>, the champion of the eight-letter list, which also spells ESTRANGE, GRANTEES, GREATENS and REAGENTS</li>
</ul>

<h2>How the letters are shuffled</h2>
<p>A scramble that leaves most letters where they started is no puzzle at all: ROCKTE is just ROCKET with a typo. So the game shuffles each word many times and keeps the arrangement with the fewest letters still in their original place. It also never shows you the answer itself, or any of its twins, as the scramble.</p>
<p>Here is how one real day looked, the puzzle for 1 November 2026: LLEB (BELL), HCERA (REACH), ATETES (ESTATE), NWNOUNK (UNKNOWN) and KGTRINCA (TRACKING).</p>
<p>With 2,250 answers to draw from, repeats are spread thin. The 1,825 rounds in 2026's daily puzzles use 1,221 different words.</p>

<h2>What this means when you play</h2>
<ul>
  <li><strong>Trust the common word.</strong> Every answer is an everyday word, so the first familiar word you see in the letters is very likely right.</li>
  <li><strong>If you spot a rare word, type it.</strong> If it is a real anagram of the answer, it counts.</li>
  <li><strong>Look for endings on long words.</strong> Seven- and eight-letter answers often end in -ING, -ED, -ER or -ION. Pull those letters aside and the rest gets much shorter.</li>
  <li><strong>Watch for twins that swap a block of letters.</strong> STREET and TESTER, or DIRECTOR and CREDITOR, keep chunks of letters together and move them. Try moving the first syllable to the end.</li>
</ul>
<p>For more techniques, read <a href="/tips/how-to-unscramble-words-anagram-tips/">how to unscramble words: techniques that actually work</a>.</p>
""",
    },
]

OTHER_TIPS = [
    ("/tips/word-ladder-puzzles-history-and-strategy/", "Word ladders: where they came from and how to solve them"),
    ("/tips/water-sort-puzzle-strategy-guide/", "Water sort puzzles: a beginner's guide to the logic"),
    ("/tips/how-to-unscramble-words-anagram-tips/", "How to unscramble words: techniques that actually work"),
    ("/tips/we-counted-the-letters-in-623-five-letter-answers/", "We counted the letters in 623 five-letter answers"),
]


def words_in(body):
    return len(re.sub(r"<[^>]+>", " ", body).split())


def page(a):
    url = f"{SITE}/tips/{a['slug']}/"
    name, play, guide = a["game"]
    mins = max(3, round((words_in(a["body"]) + len(a["lede"].split())) / 200))
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["desc"],
          "datePublished": a["date"], "dateModified": a["date"], "mainEntityOfPage": url,
          "author": {"@type": "Organization", "name": "BGameWorld"},
          "publisher": {"@type": "Organization", "name": "BGameWorld", "logo": {"@type": "ImageObject", "url": f"{SITE}/logo.webp"}},
          "image": f"{SITE}/og-image.jpg"}
    others = [o for o in ARTICLES if o is not a]
    more = [(f"/tips/{o['slug']}/", o["title"]) for o in others] + OTHER_TIPS
    more_html = "\n".join(f'    <li><a href="{h}"><b>{e(t)}</b></a></li>' for h, t in more[:4])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(a['title'])} | BGameWorld</title>
<meta name="description" content="{e(a['desc'])}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="BGameWorld">
<meta property="og:title" content="{e(a['title'])}">
<meta property="og:description" content="{e(a['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og-image.jpg">
<link rel="icon" href="/favicon.ico">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/fonts/zilla-slab-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/libre-franklin.woff2" as="font" type="font/woff2" crossorigin>
<meta name="theme-color" content="#FFFFFF">
{ADS}
<script type="application/ld+json">{json.dumps(ld)}</script>
{HEAD_STYLE}
<script src="/visit.js" defer></script>
</head>
<body>
<main>
{TOP}
  <p class="crumb"><a href="/tips/">Puzzle tips</a> / {e(a['title'])}</p>
  <h1>{e(a['title'])}</h1>
  <p class="read">BGameWorld &middot; {mins} min read &middot; <time datetime="{a['date']}">{a['date_text']}</time></p>
  <p class="lede">{e(a['lede'])}</p>
  <hr class="rule">
  <div class="article">
{a['body'].strip()}
  </div>
  <div class="box"><p><strong>Try it.</strong> Put these ideas to work in <a href="{play}">{e(name)}</a>, free in your browser, or read the <a href="{guide}">full guide</a>.</p></div>

  <h2>More puzzle tips</h2>
  <ul class="tips">
{more_html}
  </ul>

{FOOTER}
</main>
</body>
</html>
"""


def add_to_index(a):
    p = "tips/index.html"
    s = open(p, encoding="utf-8").read()
    href = f"/tips/{a['slug']}/"
    if href in s:
        return
    item = f'    <li><a href="{href}"><b>{e(a["title"])}</b><small>{e(a["desc"])}</small></a></li>\n'
    s = s.replace('  <ul class="tips">\n', '  <ul class="tips">\n' + item, 1)
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    ld = json.loads(m.group(1))
    ld["hasPart"].insert(0, {"@type": "Article", "headline": a["title"], "url": f"{SITE}{href}"})
    s = s[:m.start(1)] + json.dumps(ld) + s[m.end(1):]
    open(p, "w", encoding="utf-8").write(s)


def add_to_sitemap(a):
    p = "sitemap.xml"
    s = open(p, encoding="utf-8").read()
    loc = f"{SITE}/tips/{a['slug']}/"
    if loc in s:
        return
    s = s.replace("</urlset>", f"  <url><loc>{loc}</loc><lastmod>{a['date']}</lastmod></url>\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


for a in reversed(ARTICLES):   # reversed, so the first article ends up first in the list
    os.makedirs(f"tips/{a['slug']}", exist_ok=True)
    open(f"tips/{a['slug']}/index.html", "w", encoding="utf-8").write(page(a))
    add_to_index(a)
    add_to_sitemap(a)
for a in ARTICLES:
    print(f"{words_in(a['body']) + len(a['lede'].split()):5d} words  /tips/{a['slug']}/")
