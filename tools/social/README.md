# Social posts

Makes BGameWorld's scheduled Facebook and Pinterest posts. The Worker in `src/` posts them; this folder only builds them.
It is not served by the website (`tools` is in `.assetsignore`).

Setup (once per machine): clone the game repos the checks read from, into `/home/claude/repos` (or set `BGW_REPOS`):

    for r in wordezy wordezy-ladder Wordezy-Scramble letterezy Warmezy Lingoezy; do
      git clone --depth 1 https://github.com/shxtsrewind-coder/$r.git; done

Needs Python 3 with playwright, numpy and Pillow, plus Node 22+ (it runs Scramble's and the homepage's own code).

- `gamedata.py`: word lists, rules and checks for each game (every puzzle must have exactly one answer).
- `design.py`: the post, Pin and answer-page look, from DESIGN.md (white paper, ink, one colour per game).
- `render.py`: screenshots each post with Chromium and flags anything that spills off the card.
- `nov.py`: the puzzles for 13-26 Nov 2026 (p061-p116), the builders for each game, and `publish()`.
- `dec.py`: the puzzles for 27 Nov - 10 Dec 2026 (p117-p172). It reuses nov.py's builders and checks that no
  answer repeats an earlier post. Copy it for the next batch (new ids, start date and Linkezy file).
- `instagram.py`: Instagram carousels (the puzzle, then the answer, as JPEG slides in social/ig/) and puzzle Reels,
  written to src/instagram.json and posted by src/worker.js through src/instagram.js.
- `printables.py`: free printable puzzle sheets (word searches, scrambles, word ladders) for the second Pinterest
  account: PDFs, pages and Pins under printables/, served at printables.bgameworld.com by src/printables.js,
  Pins scheduled in src/printpins.json and published from printables.bgameworld.com/feed/<board>.xml.
- `challenge.py`: the Daily Seven posts, e.g. `python3 challenge.py 2026-11-27 2026-12-10`.
- `fanpage.py`: the Mr. Bean fan page: 2 Mr. Bean-themed puzzles and 1 picture poll a day (no Mr. Bean pictures or
  clips), images in social/fan/, schedule in src/fanposts.json, posted by src/fanpage.js. Facebook links always go in
  the Page's first comment, never in the post (src/fblink.js).

- `dec2.py`, `dec3.py`: the later fortnights (p173-p242, p243-p312). dec3.py finds and checks its puzzles automatically
  from word lists; copy it for the next batch (see AGENTS.md at the repo root for the full steps).
- `themes.py`: the post and Pin looks (Christmas Night until 6 Jan 2027, then Bold Pop); `theme_for(date)`.
- `fanpage2.py`: the fan page's second fortnight (21 Dec - 3 Jan). `shorts_dec3.py`, `instagram_dec3.py`: Shorts and
  Instagram for the same period. `reels_schedule.py`: Facebook Reels from the Short videos.
- `shop_pins.py`: Pins for the shop's own Pinterest board (`/feed/pins/shop.xml`).
- `pinaccounts.py`: CSVs for Pinterest accounts 3-5.

Outputs: `social/fb/<id>.png` (1080x1350), `social/pin/<id>.jpg` (1000x1500), `a/<id>/index.html`,
and new rows in `src/posts.json` and `src/pins.json`.
