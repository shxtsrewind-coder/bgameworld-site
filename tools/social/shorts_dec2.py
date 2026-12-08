"""YouTube Shorts for 8-22 December 2026: 5 a day, 70 in all.

The 56 puzzles of dec.py (all already on Facebook by 10 Dec, so a Short never gives an answer away early) and
dec2.py's 14 Pin-only word ladders, one a day in the 16:00 slot (word ladders are what people tap most).
    09:00 puzzle 1 · 13:00 puzzle 2 · 16:00 word ladder · 19:00 puzzle 3 · 22:00 puzzle 4
It starts at the first slot after the last scheduled Short.

    python3 shorts_dec2.py           # render social/shorts/<id>.mp4 (skips ones already made) and write src/shorts.json
"""
import json, sys
import dec, dec2, shorts, shorts_schedule as ss

def main(first="2026-12-08T16:00"):
    P, X = dec.build_puzzles(), dec2.build_extra()
    todo = [p for p in P + X if not (ss.SITE / "social" / "shorts" / f"{p['id']}.mp4").exists()]
    for k, v in shorts.make(todo).items():
        if v: print("LAYOUT", k, v)
    order = []
    for i in range(14):
        ps = P[4 * i: 4 * i + 4]
        order += [ps[0], ps[1], X[i], ps[2], ps[3]]
    out = [ss.puzzle_short(p, at) for p, at in zip(order, ss.slots(first))]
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
