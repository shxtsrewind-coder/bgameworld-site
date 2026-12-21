"""Instagram for 25 Dec 2026 - 7 Jan 2027, in the new look: dec3.py's puzzles as carousels (4 a day), the Daily
Challenge, and 2 Reels a day (the Christmas Night videos of dec2.py's puzzles, made by shorts_dec3.py).
Same slots, captions and first-comment links as instagram.py; adds to src/instagram.json after 24 Dec.

    python3 instagram_dec3.py
"""
import json, datetime as dt
import instagram as ig
import dec2, dec3

START, DAYS = dt.date(2026, 12, 25), 14

def main():
    P = dec3.build()[0]
    bad = ig.slides(P)
    for k, v in bad.items(): print("LAYOUT", k, v)
    if bad: raise SystemExit("fix the layout problems above; nothing written")
    posts = {x["id"]: x for x in json.load(open(ig.SITE / "src/posts.json"))}
    R = dec2.build_puzzles()[:2 * DAYS]
    out = []
    for i in range(DAYS):
        date = START + dt.timedelta(days=i); day = date.isoformat()
        out += [ig.carousel(p, f"{day}T{t}:00Z") for p, t in zip(P[4 * i: 4 * i + 4], ig.PUZZLE_AT)]
        out.append(ig.daily_challenge(posts[f"ch{date:%m%d}"], f"{day}T{ig.CH_AT}:00Z"))
        out += [ig.reel(p, f"{day}T{t}:00Z") for p, t in zip(R[2 * i: 2 * i + 2], ig.REEL_AT)]
    for x in out:
        for f in x.get("images", []) + [x[k] for k in ("video", "image") if k in x]: assert (ig.SITE / f).exists(), f
        assert len(x["caption"]) <= 2200 and x["caption"].count("#") <= 30, x["id"]
        assert "link in bio" not in x["caption"] and x["caption"].count(ig.POINT) == 1 and x["comment"].count("https://") == 1, x["id"]
        assert posts[x["id"].split("-", 1)[1]]["at"] < x["at"], x["id"]          # never answers before its Facebook post
    first = min(x["at"] for x in out)
    old = [x for x in json.load(open(ig.SITE / "src/instagram.json")) if x["at"] < first]
    allx = sorted(old + out, key=lambda x: x["at"])
    assert len({x["id"] for x in allx}) == len(allx)
    (ig.SITE / "src/instagram.json").write_text(json.dumps(allx, indent=1, ensure_ascii=False))
    print(len(out), "Instagram posts,", out[0]["at"], "->", out[-1]["at"], f"({len(allx)} in all)")

if __name__ == "__main__":
    main()
