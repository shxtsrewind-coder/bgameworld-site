"""YouTube Shorts for 22 Dec 2026 - 5 Jan 2027: 5 a day, 70 in all, in the Christmas Night look.

dec2.py's 56 puzzles (all on Facebook by 24 Dec; a Short never comes before its Facebook post) and dec3.py's
14 Pin-only word ladders, one a day in the 16:00 slot, as shorts_dec2.py did.
    09:00 puzzle 1 · 13:00 puzzle 2 · 16:00 word ladder · 19:00 puzzle 3 · 22:00 puzzle 4
The same videos then go out as Facebook Reels (reels_schedule.py) and Instagram Reels (instagram.py).

    python3 shorts_dec3.py           # render social/shorts/<id>.mp4 (skips ones already made) and write src/shorts.json
"""
import json, sys
import dec2, dec3, shorts, themes, shorts_schedule as ss

def order():
    P, X = dec2.build_puzzles(), dec3.build()[1]
    out = []
    for i in range(14):
        ps = P[4 * i: 4 * i + 4]
        out += [ps[0], ps[1], X[i], ps[2], ps[3]]
    return out

def main(first="2026-12-22T16:00"):
    seq = order()
    slots = list(zip(seq, ss.slots(first)))
    for p, at in slots: p["theme"] = themes.theme_for(at)
    todo = [p for p, _ in slots if not (ss.SITE / "social" / "shorts" / f"{p['id']}.mp4").exists()]
    rep = shorts.make(todo)
    bad = {k: v for k, v in rep.items() if v}
    for k, v in bad.items(): print("LAYOUT", k, v)
    if bad: raise SystemExit("fix the layout problems above; schedule not written")
    out = [ss.puzzle_short(p, at) for p, at in slots]
    by_id = {x["id"]: x for x in json.load(open(ss.SITE / "src/posts.json"))}
    for s in out:
        assert (ss.SITE / s["file"]).exists(), s["file"]
        assert len(",".join(s["tags"])) < 450 and len(s["description"]) < 4500
        pid = s["id"][3:]
        if pid in by_id: assert by_id[pid]["at"] < s["at"], s["id"]     # never before its Facebook post
    old = [s for s in json.load(open(ss.SITE / "src/shorts.json")) if s["at"] < out[0]["at"]]
    (ss.SITE / "src/shorts.json").write_text(json.dumps(old + out, indent=1, ensure_ascii=False))
    print(len(out), "Shorts,", out[0]["at"], "->", out[-1]["at"])

if __name__ == "__main__":
    main(*sys.argv[1:2])
