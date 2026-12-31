"""Word lists for the Word Ladder Solver (bgameworld.com/tools/word-ladder-solver/).

Same recipe as Wordezy Ladder's scripts/build_words.py (ENABLE "popular" list, filtered by OpenSubtitles
frequency), for 3- to 6-letter words, with a stricter family filter: the solver shows routes to anyone
who types two words, so no slur, swear word or adult word may ever appear in one.

  python3 build_lists.py <src dir> <out dir>

Writes words-3.json ... words-6.json: {"valid": [...], "core": [...]}.
  valid: words someone may type as the start or the end.
  core: everyday words a ladder may step through (the big connected web only), most common first.
And stats.json: per length, word counts, the best-connected words and the longest shortest ladder.
"""
import json
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

popular = {w.strip() for w in open(SRC / "popular.txt") if w.strip().isalpha() and w.strip().islower()}
rank = {}
for i, line in enumerate(open(SRC / "en_50k.txt")):
    w = line.split()[0]
    if w.isalpha() and w.islower() and w not in rank:
        rank[w] = i

# The game's own lists (scripts/build_words.py), copied.
BLOCK = set("""
sex sexy nude porn rape rapes kill dead died dies gore guns shot stab bomb nazi slut whore fuck fucks
cunt dick dicks cock cocks suck sucks tits boob boobs butt piss poop shit crap damn hell homo dyke fags
pimp pimps jizz anal anus arse arses dong dork twat wank weed dope drug drugs coke porn porno horny
lust nazi jews jesus satan fart farts pee pees puke rapist killer dildo penis semen vagina boner
bitch pussy prick raped naked booty kinky fanny slave slaves sissy drunk death dying bleed lynch butch
wench spank fatty bowel trans coma pope scum dumb goddamn bible holy
blah geez gosh heck jeez nope oops ouch whew yikes youse hallo golly homey bleep quid
""".split())
NOT_EVERYDAY = set("""
meth turd sluts gays gods bums thong thug kills blood crack pill pills whip tomb grave jail beer beers smoke
guts spit dang bled
""".split())
NAMES = set("""
john jack mike tony nick jake matt carl rick josh dean joey beth jess cole maya toby jill paul mark
ross kate anna sara emma lucy mary jane adam eric ryan ivan alex mona nora rosa tina gary dave sean
kent kirk mick chad hong yang ford ohio iowa utah rome asia bach marx
peter henry harry jimmy billy tommy bobby roger maria jerry kelly laura jenny louis terry jesse molly
sally donna nancy randy ralph shawn sonny riley colin benny homer frank perry romeo erica tracy
alan baba brad cory hank kane mack marc milo ruth saul shaw tate troy vera
belle brock chang chico chile china dutch greek jones kerry lacey marge morse nelly paris patsy roman
serge smith sykes wally willy missy triad
""".split())
# Stricter, for a page anyone can type into: slurs, sexual words, swearing, drugs, violence.
EXTRA = set("""
fag faggy faggot fagot homos dykes spic spics kike kikes chink chinks gook gooks coon coons tranny retard retards
spaz spazz spastic cripple gimp gimps midget wop wops jap japs paki pakis negro negroes honky honkie gypsy gypsies gyp gyps
turk turks heil hitler nazis tit titty titties cum cums anally boners horniest hornier sexier sexes sexed nudes nudity
porns porny pervert perv pervs prick pricks pimp pimped orgy orgies orgasm erotic erotica fetish kinkier stripper
bimbo bimbos hooker hookers hussy hussies skank skanky slutty whores whored bitchy bitches bastard bastards
damned damns dammit hells crappy craps crapped pissed pisser pissy shitty turds farted farting dong dongs schlong
weeds stoned stoner junkie junkies cocaine heroin opium meth crack cracks crackhead
kills killed killing murder murders gun gunned stabs stabbed bombs bomber suicide hanged noose rapes
drunks drunken booze boozy vomit vomits puked pukes poops pooped poopy feces urine
satanic hellish damnit
""".split())
EXTRA |= set("ass asses jew jews shag shags poof poofs toke tokes bong bongs queer queers bloody bugger buggers hoe hoes tit sucked sucker suckers".split())
# Fine to type as a start or an end, but odd in a route someone else will read: names, sounds, abbreviations, slang.
CORE_DROP = set("""
ain ana ava ave ben bob cee cox deb dee del dex dom gay god jin joe kat kay ken las lex lin mae mel nam nan pam rex sal sim
ted tom tae til tis wha umm hmm shh tsk hup heh hah bah nah yah bum bra pas sec cos goa ole yin lam kip mon med sod
babu cain carr casa cobb gaby holt huck lang lars luna mina mort ness para shay tung tory puss
balls bummed bummer heller shelly glover
""".split())
SUBSTR = re.compile(r"fuck|shit|cunt|bitch|nigg|whore|slut|wank|twat|pussy|penis|vagin|porn|dildo|jizz|nazi|hitler|rapist|faggot")
FUNCTION = set("""
that have your just here they will when were then than some very only over into also such upon whom
thou thee from with this what them been
about their there where which would should could after again those these other while since until
under above among whose
""".split())
GHOSTS = {"cant", "wont", "dont", "isnt", "aint", "shes", "hes", "ill", "youre", "theyre", "didnt", "wasnt", "thats",
          "whats", "lets", "youll", "theyll", "itll", "weve", "youve", "ive", "id", "im"}


def bad(w):
    return w in BLOCK or w in EXTRA or w in NAMES or SUBSTR.search(w) is not None


def neighbours(words):
    buckets = defaultdict(list)
    for w in words:
        for i in range(len(w)):
            buckets[w[:i] + "_" + w[i + 1:]].append(w)
    adj = {w: set() for w in words}
    for group in buckets.values():
        for a in group:
            for b in group:
                if a != b:
                    adj[a].add(b)
    return adj


def components(adj):
    seen, comps = set(), []
    for s in adj:
        if s in seen:
            continue
        comp, q = {s}, deque([s])
        while q:
            for nb in adj[q.popleft()]:
                if nb not in comp:
                    comp.add(nb)
                    q.append(nb)
        seen |= comp
        comps.append(comp)
    return sorted(comps, key=len, reverse=True)


def bfs_far(adj, s):
    dist, q = {s: 0}, deque([s])
    while q:
        w = q.popleft()
        for nb in adj[w]:
            if nb not in dist:
                dist[nb] = dist[w] + 1
                q.append(nb)
    far = max(dist, key=dist.get)
    return far, dist[far]


# valid limit, core limit (OpenSubtitles rank); 4 and 5 are the game's own settings
LIMITS = {3: (6000, 12000), 4: (9000, 15000), 5: (12000, 16000), 6: (14000, 30000)}
stats = {}
for n, (valid_limit, core_limit) in LIMITS.items():
    valid = sorted(w for w in popular if len(w) == n and not bad(w) and len(set(w)) >= 2
                   and rank.get(w, 10**9) < valid_limit * 4)
    core = [w for w in valid if rank.get(w, 10**9) < core_limit and w not in GHOSTS and w not in NOT_EVERYDAY and w not in CORE_DROP]
    adj = neighbours(core)
    main = components(adj)[0]
    core = sorted(main)
    madj = {w: adj[w] & main for w in main}
    hubs = sorted(main, key=lambda w: (-len(madj[w]), rank.get(w, 10**9)))[:8]
    # longest shortest ladder: double sweep from a few common words, then exact check from the far ends
    best = (0, None, None)
    starts = sorted(main, key=lambda w: rank.get(w, 10**9))[:40]
    for s in starts:
        a, _ = bfs_far(madj, s)
        b, d = bfs_far(madj, a)
        if d > best[0]:
            best = (d, a, b)
    # core in order of how common the word is, so the solver can show the most familiar ladder first
    json.dump({"valid": valid, "core": sorted(core, key=lambda w: rank.get(w, 10**9))}, open(OUT / f"words-{n}.json", "w"), separators=(",", ":"))
    stats[n] = {"valid": len(valid), "core": len(core), "hubs": [[h, len(madj[h])] for h in hubs],
                "longest": {"moves": best[0], "from": best[1], "to": best[2]}}
    print(n, "valid", len(valid), "core", len(core), "hubs", hubs[:4], "longest", best, file=sys.stderr)
json.dump(stats, open(OUT / "stats.json", "w"), indent=1)
