"""Video Pins for the main Pinterest account by CSV bulk upload (Settings > Import content > Upload .csv).

The bulk upload takes videos as well as images: "Media URL" is the public .mp4 and "Thumbnail" says which
frame is the cover (seconds into the video). These are the puzzle Shorts already on the site
(social/shorts/<id>.mp4, 9:16, about 15 seconds, answer at the end), 2 a day at 13:00 and 21:00 Lagos,
between the account's 4 image Pins. The Pinterest API's own video queue (src/pinvideos.json, Linkezy
gameplay) is left out so nothing is pinned twice if the app ever leaves Trial access.

Weighted towards what brings players from Pinterest (word ladders) and towards Warmezy, which lost most of
its Daily Challenge days when the challenge went from 7 games to 3.

    python3 pinvideo_csv.py        # writes data/pinvideos/BGameWorld-Pinterest-videos.csv
"""
import csv, json, pathlib, datetime as dt

SITE = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).parent / "data" / "pinvideos"
START, HOURS = dt.date(2026, 12, 16), (12, 20)                 # UTC: 13:00 and 21:00 in Lagos
BOARD = {"word": "Word Puzzles", "logic": "Logic Puzzles", "language": "Language Quizzes"}
WANT = [("ladder", 20), ("warmezy", 12), ("wordezy", 10), ("scramble", 6), ("search", 6), ("letterezy", 6)]
COLS = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]
KEYS = {"ladder": "word ladder, word ladder puzzle, brain teaser, word game", "warmezy": "guess the word, semantic word game, word puzzle, brain teaser",
        "wordezy": "wordle, five letter words, word puzzle, daily word game", "scramble": "word scramble, unscramble words, anagram puzzle, word game",
        "search": "word search, word find, word puzzle, brain game", "letterezy": "anagram, word puzzle, letter game, brain teaser"}

def main():
    pins = {p["id"]: p for p in json.load(open(SITE / "src" / "pins.json"))}
    have = sorted(f.stem for f in (SITE / "social" / "shorts").glob("*.mp4"))
    by = {}
    for pid in have:
        p = pins.get(pid)
        if p: by.setdefault(p["game"], []).append(p)
    lists = []
    for game, n in WANT:
        xs = by.get(game, [])[::-1][:n]                         # newest puzzles first
        assert len(xs) == n, (game, len(xs))
        lists.append(xs)
    # spread each game evenly through the month
    seq = sorted(((i + .5) / len(xs), k, x) for k, xs in enumerate(lists) for i, x in enumerate(xs))
    seq = [x for *_, x in seq]
    rows = []
    for i, p in enumerate(seq):
        at = dt.datetime.combine(START + dt.timedelta(days=i // 2), dt.time(HOURS[i % 2]))
        title = f"{p['title']} | 10-Second Challenge"
        if len(title) > 100: title = p["title"][:100]
        desc = (p["description"].replace("Tap the Pin to play today's free puzzle", "Watch to the end for the answer, then tap the Pin to play today's free puzzle")
                .replace("Tap the Pin to play this exact ladder", "Watch to the end for the answer, then tap the Pin to play this exact ladder"))
        desc = desc.replace("Tap the Pin for the answer, then play", "Watch to the end for the answer, then tap the Pin to play")
        if "Watch to the end" not in desc:
            desc = desc.replace(" Word puzzle,", " Watch to the end for the answer. Word puzzle,", 1) if " Word puzzle," in desc else desc + " Watch to the end for the answer."
        if "from=" in p["link"]:
            desc = desc.replace("play today's free puzzle at bgameworld.com", "play this exact ladder free at bgameworld.com")
        link = p["link"].replace("utm_medium=social", "utm_medium=video").replace(f"utm_content={p['id']}", f"utm_content=v-{p['id']}")
        assert "utm_medium=video" in link and f"utm_content=v-{p['id']}" in link, link
        rows.append({"Title": title, "Media URL": f"https://bgameworld.com/social/shorts/{p['id']}.mp4", "Pinterest board": BOARD[p["board"]],
                     "Thumbnail": "1", "Description": desc[:500], "Link": link, "Publish date": at.strftime("%Y-%m-%dT%H:%M:00"),
                     "Keywords": KEYS[p["game"]]})
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "BGameWorld-Pinterest-videos.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    print(path, len(rows), rows[0]["Publish date"], "->", rows[-1]["Publish date"])
    return rows

if __name__ == "__main__":
    main()
