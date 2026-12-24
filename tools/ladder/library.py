"""Builds the Ladder Pass library: word ladders between pairs of everyday words that belong together
(SHIP→BOAT, MOON→STAR), each checked like the Pin ladders. The output holds the puzzles people pay
for, so it is written OUTSIDE this public repo (default /home/claude/work/ladder_library.json) and goes
into the database, never into a served file.

  python3 library.py [--out PATH]

Pairs: two everyday words that are real things of the same kind (WordNet: two animals, two foods, two
kinds of weather...) and close in meaning (Warmezy's word vectors), or true opposites (WordNet antonyms
plus a hand list). A pair is kept when its shortest route uses only everyday words (the game's CORE list),
passes the blocklist, and is 3 to 7 moves long. Needs nltk's WordNet (NLTK_ALLOW_PROXIED_URLOPEN=1 to
download it through a proxy).
"""
import argparse, json, os, random, collections
import numpy as np

REPOS = os.environ.get("BGW_REPOS", "/home/claude/repos")
WORDS = json.load(open(os.environ.get("LADDER_WORDS", "/home/claude/work/ladder_words.json")))

# Never in a start, target or route word: Warmezy's blocklist plus words that don't suit a family puzzle.
# Fine inside a route, but not as a start or target word (odd pairs: BIRD/MALE, LUNG/LOBE).
NOT_END = set("""
male males female hind lice louse flea fleas hash diet dung duct lobe flesh chip wine wines sins fist sick
must leak cola till gene grub mina tuna loves cares
""".split())
EXTRA_BLOCK = """
coca
arse arses bums bum boob boobs butt butts crap crud damn dang dong dongs dork dyke fags fart farts fats
hell hoes homo piss poop poos porn puke pukes pube rape raped sexy sexes slut sluts snot spit tits turd
twat wank weed whip whips whore drunk drug drugs dope dopy kill kills dead deads died dies gore guns gun
bomb bombs nazi nazis cult cults pimp pimps thug thugs jail ugly vomit idiot dumb moron stupid crack
booze beer beers vodka rum lager cigar smoke pills pill fight guts bleed blood bled
grave graves tomb tombs coffin hang hung noose sins sin satan demon devil hells cunt cunts faggy
""".split()
BLOCK = set(open(f"{REPOS}/Warmezy/data/blocked.txt").read().split()) | set(EXTRA_BLOCK)
# Never in a route either. The game's everyday list has already lost the worst words; SNOT is still in it
# (a posted ladder needs it), so a library ladder whose route goes through it is skipped.
ROUTE_AVOID = {"snot"}

OPPOSITES = """cold warm|fast slow|hard soft|good evil|love hate|rich poor|head tail|east west|rise fall|push pull
open shut|give take|wild tame|more less|pass fail|lose find|sink swim|dawn dusk|true fake|fair foul|loud calm
tall tiny|near afar|work play|left right|wise fool|full bare|early later|light heavy|black white|north south
above below|dirty clean|noisy quiet|wrong right|upper lower|inner outer|sharp blunt|enter leave|sweet sour
happy angry|giant small|start close|first final|bless curse|cheap price|floor ceil|truth false|young elder""".replace("\n", "|").split("|")

# WordNet categories a word's main meaning must fall in, and the theme each one becomes. People and
# places are left out: their words have too many meanings (LEFT, SIDE, POST) to pair well.
THEMES = {
    "noun.animal": "Animals", "noun.food": "Food & drink", "noun.plant": "Plants & nature", "noun.object": "Plants & nature",
    "noun.phenomenon": "Weather & sky", "noun.artifact": "Things around us", "noun.substance": "Stuff & materials",
    "noun.body": "Body", "noun.quantity": "Numbers", "noun.time": "Time", "noun.feeling": "Feelings",
    "noun.act": "Sport & play", "noun.communication": "Words & music", "noun.shape": "Shapes",
    "verb.motion": "On the move", "verb.consumption": "Eat & drink", "verb.weather": "Weather & sky", "verb.creation": "Make & do",
}
# Same-kind pairs need this much meaning in common; looser kinds need more.
MIN_SIM = {"noun.artifact": 0.42, "noun.act": 0.42, "noun.communication": 0.42, "noun.time": 0.48, "verb.creation": 0.45, "verb.motion": 0.40,
           # Tight kinds: any two animals, foods, plants... make a fair pair (GOAT and WOLF), so only a low bar.
           "noun.animal": 0.12, "noun.food": 0.15, "noun.plant": 0.15, "noun.object": 0.22, "noun.phenomenon": 0.2,
           "noun.substance": 0.2, "colour": 0.1, "noun.body": 0.25, "noun.feeling": 0.25}
COLOURS = set("blue pink gold grey gray navy teal lime rose ruby jade rust mint plum cyan black white green brown amber ivory coral cream olive peach lemon khaki lilac mauve beige".split())

def main_sense(word):
    """The WordNet category of a word's most common meaning, or None. A noun category only counts when the
    word is used as a noun more than as anything else (so LEFT, a direction, isn't a place)."""
    from nltk.corpus import wordnet as wn
    syns = wn.synsets(word)
    if not syns: return None
    cnt = lambda s: sum(l.count() for l in s.lemmas() if l.name().lower() == word) + 0.5
    by_pos = {}
    for sy in syns: by_pos[sy.pos()] = by_pos.get(sy.pos(), 0) + cnt(sy)
    top_pos = max(by_pos, key=by_pos.get)
    best = max((sy for sy in syns if sy.pos() == top_pos), key=cnt)
    return best.lexname()

def is_creature(w):
    """An animal itself, not a part of one (TAIL, BEAK and CLAW are 'animal' words in WordNet too)."""
    from nltk.corpus import wordnet as wn
    for sy in wn.synsets(w, "n")[:3]:
        if sy.lexname() == "noun.animal" and any("animal.n.01" in [h.name() for h in p] for p in sy.hypernym_paths()):
            return True
    return False

def same_word(a, b):
    """FOOT/FEET, WIFE/WIVES: two forms of one word."""
    from nltk.corpus import wordnet as wn
    return wn.morphy(a) == wn.morphy(b) or wn.morphy(a) == b or wn.morphy(b) == a

def antonyms(word):
    from nltk.corpus import wordnet as wn
    return {a.name().lower() for s in wn.synsets(word) if s.pos() in "nas" for l in s.lemmas() if l.name().lower() == word for a in l.antonyms()}

def base_verb(w):
    """A verb in its plain form (WALK, not CAME or WALKS)."""
    from nltk.corpus import wordnet as wn
    return wn.morphy(w, "v") == w and w not in IRREGULAR_PAST

IRREGULAR_PAST = set("came went gone flew sank sunk fell rode rose drew drove swam spun shot fled hung lent lost made paid sold told took woke wore wove".split())

def plural(w): return w.endswith("s") and not w.endswith("ss")

def web(core):
    buckets = collections.defaultdict(list)
    for w in core:
        for i in range(len(w)): buckets[w[:i] + "_" + w[i+1:]].append(w)
    def nbrs(w):
        for i in range(len(w)):
            for x in buckets.get(w[:i] + "_" + w[i+1:], ()):
                if x != w: yield x
    return nbrs

def bfs_route(nbrs, a, b, maxd=7):
    prev, frontier, seen = {}, [a], {a}
    for _ in range(maxd):
        nxt = []
        for w in frontier:
            for x in nbrs(w):
                if x in seen: continue
                seen.add(x); prev[x] = w; nxt.append(x)
                if x == b:
                    r = [b]
                    while r[-1] != a: r.append(prev[r[-1]])
                    return r[::-1]
        frontier = nxt
    return None

NUMBERS = set("zero four five nine eight seven three dozen".split())

def level(par): return "easy" if par <= 4 else "medium" if par == 5 else "hard"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="/home/claude/work/ladder_library.json"); args = ap.parse_args()
    assert not os.path.abspath(args.out).startswith(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))), "keep the library out of the public repo"
    vocab = open(f"{REPOS}/Warmezy/data/vocab.txt").read().split()
    idx = {w: i for i, w in enumerate(vocab)}
    V = np.fromfile(f"{REPOS}/Warmezy/data/vectors.i8", dtype=np.int8).reshape(len(vocab), 300).astype(np.float32)
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    out, seen = [], set()
    for L in (4, 5):
        # Routes come from the game's own everyday web, so par, hints and Show route all agree with it.
        nbrs = web(WORDS[f"CORE_{L}"])
        valid = set(WORDS[f"VALID_{L}"])
        everyday = set(WORDS[f"CORE_{L}"]) | set(WORDS[f"ENDS_{L}"])
        ends = [w for w in WORDS[f"ENDS_{L}"] if w not in BLOCK and w in idx]
        def add(a, b, sim, theme, source):
            key = tuple(sorted((a, b)))
            if key in seen or a == b: return False
            if a in NOT_END or b in NOT_END or a not in valid or b not in valid: return False
            r = bfs_route(nbrs, a, b)
            if not r or not 3 <= len(r) - 1 <= 7 or any(w in BLOCK or w in ROUTE_AVOID for w in r): return False
            seen.add(key)
            out.append({"length": L, "start": a, "target": b, "par": len(r) - 1, "route": r,
                        "level": level(len(r) - 1), "theme": theme, "sim": round(float(sim), 3), "source": source})
            return True
        # 1. Opposites: the hand list, then WordNet's antonyms between everyday words.
        for pair in OPPOSITES:
            a, b = pair.split()
            if len(a) == len(b) == L and a in everyday and b in everyday and a not in BLOCK and b not in BLOCK:
                add(a, b, 1.0, "Opposites", "opposites")
        for a in sorted(everyday - BLOCK):
            for b in sorted(antonyms(a)):
                if len(b) == L and b in everyday and b not in BLOCK:
                    add(a, b, 0.99, "Opposites", "antonym")
        # 2. Things of the same kind that are close in meaning (every everyday word may start or end one).
        common = {w for w in WORDS[f"VALID_{L}"] if w in idx and idx[w] < 15000}
        pool = [w for w in sorted(everyday | common) if w not in BLOCK and w in idx]
        kind = {w: ("colour" if w in COLOURS else main_sense(w)) for w in pool}
        things = [w for w in pool if (kind[w] in THEMES or kind[w] == "colour") and (kind[w] != "noun.quantity" or w in NUMBERS)
                  and (not kind[w].startswith("verb.") or base_verb(w)) and (kind[w] != "noun.animal" or is_creature(w))]
        E = V[[idx[w] for w in things]]
        S = E @ E.T
        np.fill_diagonal(S, -1)
        for i, a in enumerate(things):
            for j in np.argsort(-S[i])[:120]:
                b = things[j]
                need = MIN_SIM.get(kind[a], 0.32)
                if S[i, j] < need: break
                if kind[a] != kind[b] or sum(x != y for x, y in zip(a, b)) < 2 or same_word(a, b) or plural(a) != plural(b): continue
                add(a, b, S[i, j], "Colours" if kind[a] == "colour" else THEMES[kind[a]], "same kind")
        # 3. Strong pairs across kinds (KICK and BALL, SHIP and SAIL), when both are real things or actions.
        for i, a in enumerate(things):
            for j in np.argsort(-S[i])[:8]:
                b = things[j]
                if S[i, j] < 0.55: break
                if kind[a] == kind[b] or sum(x != y for x, y in zip(a, b)) < 2 or same_word(a, b) or plural(a) != plural(b): continue
                if not (kind[a].startswith("noun.") and kind[b].startswith("noun.")) or "noun.time" in (kind[a], kind[b]): continue
                add(a, b, S[i, j], "Mixed", "related")
    rnd = random.Random(7)
    cores = {4: set(WORDS["CORE_4"]), 5: set(WORDS["CORE_5"])}
    for p in out:  # direction: either way round (fixed by a seed so reruns match), but the game can only
        # reach a target in its everyday list, so a rarer word always stays the start.
        if p["start"] in cores[p["length"]] and rnd.random() < 0.5:
            p["start"], p["target"], p["route"] = p["target"], p["start"], p["route"][::-1]
    out.sort(key=lambda p: (-p["sim"]))
    for n, p in enumerate(out, 1): p["id"] = f"L{n:05d}"
    json.dump(out, open(args.out, "w"))
    c = collections.Counter((p["length"], p["level"]) for p in out)
    print(len(out), "ladders ->", args.out)
    print("by length/level:", dict(sorted(c.items())))
    print("by theme:", collections.Counter(p["theme"] for p in out).most_common())

if __name__ == "__main__":
    main()
