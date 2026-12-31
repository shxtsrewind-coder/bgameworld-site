# BGameWorld: handover for AI agents

Read this before changing anything. It is the running knowledge of the project: how it fits together, how to make
the fortnightly batch of social posts, and the rules learned the hard way. Keep it up to date when you change how
something works.

## Working with the owner

- The owner runs BGameWorld alone, from Nigeria (Lagos time, UTC+1). The audience is mostly in the US. Every time in
  the schedule files is UTC.
- Explain things in plain words, briefly. Say what you changed and what it means for the site, not a list of commands.
- `main` is the live site: every push to `main` deploys within about two minutes. Do risky work on a branch and
  merge it when it's checked.
- Ask before you launch something new (a game, a page, a feature), spend money, or post on a new account.
  Fixes and the routine fortnightly batch don't need asking.
- Anything the owner must do themselves (tokens, logins, settings in Facebook, Pinterest, Gumroad, Google):
  give them the exact steps.

## How it fits together

| Piece | Where | Notes |
|---|---|---|
| Website + posting robot | this repo → Cloudflare Worker `bgameworld-site` | Auto-deploys from `main`. Static files are the repo minus `.assetsignore` (`tools/`, `src/` are not served). `src/worker.js` handles routes and a cron every 30 minutes that posts everything scheduled. |
| Games | one GitHub repo + one Worker each | Served at `bgameworld.com/play/<game>/` through service bindings (`wrangler.jsonc`). The old `<game>.bgameworld.com` addresses redirect there. Repos (owner `shxtsrewind-coder`): wordezy, wordezy-search, Wordezy-Scramble, wordezy-ladder, Warmezy, letterezy, Lingoezy, sortezy, linkezy, mergezy, plus When & Where (service `when-where`). Jigsaw, Make and Slider live under `play/` in this repo. |
| Accounts + stats | Supabase project `wordlock` (ref `hkcvtoozpeybwehqtiif`) | Players are anonymous Supabase users until they join. Admin page: `/admin/` (owner's login) reads RPCs `admin_activity_overview`, `admin_traffic_sources`, `admin_signup_funnel`, `admin_mail_stats`, `admin_shop_stats`, `admin_members`. |
| Shop | `/shop/` | Sells PDFs through Gumroad's pop-up checkout. `shop/index.html` holds the product list (`PRODUCTS`, `BUNDLE`, `KIDS`). `/shop/#<product-id>` scrolls to and highlights a product. Paid PDFs are never in this repo. |
| Posting state + tokens | Cloudflare KV namespace `SOCIAL`, Worker secrets | Only the owner enters secrets, in Cloudflare (type Secret). |
| Daily puzzle email | Resend, from the Worker's mail cron | `src/dailyladders.json` holds the ladders. |
| Social posts tooling | `tools/social/` | Builds images, answer pages and schedules (see below and `tools/social/README.md`). |

Design: `DESIGN.md` (the site's white-paper look) and `PRODUCT.md`. `PRODUCT.md` still says games live on
subdomains; they now live at `/play/<game>/`.

### Reading the numbers

- `visits`: one row per browser tab per site. A game at `/play/wordezy-ladder/` is recorded as site
  `wordezyladder.bgameworld.com`. A Pin click usually makes two rows: the `/a/pNNN/` page and the game it forwards to.
  So "visits" are page loads, not people; count `distinct player_id` for people.
- `game_starts`: first tap or key in a game. `game_finishes`: every finished game (the game fires `bgw:finished`,
  `account.js` calls `log_finish`). `bgw_finishes(day)` merges these with each game's own score tables.
- `log_finish` drops a game name it doesn't know (`bgw_art_slug`), silently: add new game names there. Wordezy
  Ladder's Pin, extra and challenge ladders are all recorded as `wordezy-ladder-link`.
- `signup_steps`: the join funnel (`asked`, `started`, `code_sent`, `joined`, `subscribed`, ...).
- Split by device with the user agent (`ua ~* 'android'`, `'iphone|ipad'`). That's how the Android bug below was found.
- The admin RPCs refuse anyone but the admin; to call one from SQL, set `request.jwt.claims` to an admin's id first.

## What posts automatically, and until when

The admin page warns 3 days before any of these run out.

| Channel | Schedule file | Runs out after | Next ids / first free slot |
|---|---|---|---|
| Facebook puzzle posts (4 a day) + Daily Challenge post | `src/posts.json` | 7 Jan 2027 | p313; challenge `ch0108` |
| Pinterest, main account (puzzle boards) | `src/pins.json` boards `word`, `logic`, `language` → `/feed/pins/<board>.xml` | 7 Jan 2027 | — |
| Pinterest, main account, shop board "Printable Puzzle Packs" | `src/pins.json` board `shop` → `/feed/pins/shop.xml` | 5 Jan 2027 | s072 |
| Instagram (4 carousels, the challenge, 2 Reels a day) | `src/instagram.json` | 7 Jan 2027 | Reels used videos p173–p200 |
| Facebook Reels (2 a day) | `src/reels.json` | 5 Jan 2027 10:30 | next slot 5 Jan 20:30, videos p201+ |
| YouTube Shorts (5 a day) | `src/shorts.json` | 5 Jan 2027 13:00 | next slot 5 Jan 16:00 |
| Mr. Bean fan page (2 puzzles + 1 poll a day) | `src/fanposts.json` | 3 Jan 2027 | mb57, mbp29 |
| Pinterest video Pins (API, sandbox until Pinterest grants Standard access) | `src/pinvideos.json` | — | — |

Pinterest accounts 2 to 5 are fed by CSV files the owner uploads by hand (`tools/social/data/pinaccounts/`,
printables). As of 21 Dec they had sent almost no visitors. The `all.xml` feed never includes shop Pins.
A Pin with `"via": "csv"` was posted by CSV upload, so the feed leaves it out.

## The fortnightly batch

Every puzzle is built and checked by `tools/social/gamedata.py` with the games' own word lists: one answer only,
nothing repeated from earlier posts (it reads the old answer pages in `a/`), and the layout must fit (`render.py`).
The look comes from `tools/social/themes.py`: `theme_for(date)` gives Christmas Night (`xmas`) up to 6 Jan 2027 and
Bold Pop (`pop`) after. Any post with `p["theme"]` gets that look through `design.post_html`.

### One-time setup on a new machine

1. Clone the game repos the checks read, and point `BGW_REPOS` at the folder:
   `for r in wordezy wordezy-ladder Wordezy-Scramble letterezy Warmezy Lingoezy; do git clone --depth 1 https://github.com/shxtsrewind-coder/$r.git; done`
2. Python 3 with `playwright` (then `playwright install chromium`), `numpy`, `Pillow`; Node 22+; `ffmpeg`.
3. Fonts: Zilla Slab and Libre Franklin load from `fonts/`. The themes also use Archivo Black, Inter, Lora, Bitter,
   Anonymous Pro and Poppins as installed system fonts: install them (Google Fonts) or the renders change and the
   font check fails.
4. `gh` logged in to GitHub, to push and to check deploys:
   `gh api repos/shxtsrewind-coder/bgameworld-site/commits/<sha>/check-runs --jq '.check_runs[] | "\(.status) \(.conclusion)"'`

### Steps (the batch starting 8 Jan 2027 as the example)

Copy last batch's script for each step, change its dates, ids and word lists, run it, look at the images, commit.

1. **Facebook posts + Pins**: copy `dec3.py` to e.g. `jan1.py`. Set `START` (2027-01-08), `FIRST_ID = 313`,
   `EXTRA_ID = 369`, and new seasonal word lists (January: winter, cosy, new start). Keep `PLAN` (a ladder every day,
   no game twice a day). `python3 jan1.py` writes `social/fb/`, `social/pin/`, `a/<id>/`, `src/posts.json`,
   `src/pins.json`. Each finder tries candidates and skips ones that fail a check; add more candidates if it stops
   with "only N ...".
2. **Daily Challenge posts**: `python3 challenge.py 2027-01-08 2027-01-21` (it reads the homepage's own game picker).
3. **Shorts**: copy `shorts_dec3.py`: dec3's 56 puzzles (p243–p298) plus the new batch's 14 Pin-only ladders,
   from 2027-01-05T16:00. **First** give `shorts.py` a Bold Pop style: it only has `XMAS_CSS` now and falls back to
   the old white card. The draining bar is drawn over a solid strip, so `BAR_BG[theme]` must equal that strip's colour.
4. **Facebook Reels**: `python3 reels_schedule.py 2027-01-05T20:30 p201 p228` (uses the Short videos).
5. **Instagram**: copy `instagram_dec3.py` (new `START`, the new batch's puzzles, Reels from videos p201 on).
6. **Mr. Bean fan page**: copy `fanpage2.py` (`START` 2027-01-04, `FIRST_PUZZLE = 57`, `FIRST_POLL = 29`, new
   winter lists). Its poll card has only the Christmas style: add a Bold Pop one from 7 Jan.
7. **Shop Pins**: `shop_pins.py` reads the products from `shop/index.html`. After 4 Jan, plan the next season's
   products and designs (the Christmas ones stop making sense).
8. Look at a contact sheet of the new images, then `git pull --rebase`, commit, push, and check the deploy.

### What the checks don't catch (judge these yourself)

- **Meaning.** For Warmezy, print `gamedata.warm_options(secret)["top"]` and make sure the closest words match the
  sense you mean. "cocoa" gave commodities, "sledge" hammers, "resolution" the UN.
- **Taste.** No gross or touchy words in a ladder's route (a SNOW route went through SNOT), and no awkward false
  friends ("constipated" was skipped). Family audience.
- **Season.** No "last-minute gift" after Christmas, nothing Christmas after New Year.
- **Repeats across Pinterest accounts.** The extra accounts' ladders are in `pinaccounts.LADDERS`; don't reuse them.

## Daily Jigsaw and Picture Slider (this repo, `play/jigsaw/`, `play/slider/`, `play/make/`)

- Renamed from "Christmas Jigsaw" / "Christmas Slider" on 30 Dec 2026, when everything Christmas came off the website
  (the homepage's `xm-*` classes are now just its look: hero, poster cards, pill toggles, in the site's purple).
- Pictures: `play/pictures.js`, the same list for both games, today's picture by date. Until the new all-year set
  is in, the list is still the 13 Christmas photos. `?pic=<slug>` opens a given picture (for Pins and posts).
- Art (`art/jigsaw-*`, `art/slider-*`, `play/*/og.jpg`) is drawn in code, no photos: `make.py` kept outside the repo.
- The seasonal shop packs (Christmas) stay on sale, lower down `/shop/`; Ocean kids packs and the Pass come first.

## Notification bell (live since 30 Dec 2026)

- **What:** messages from the owner to players. A bell in the top bar of the site's pages shows a red count;
  a tap opens the inbox (title, text, optional button, date). Nothing pops up. Games (`/play/`) have no bell:
  the newest unread message shows on the game's finish card instead (`account.js` `msgBlock`), with "N more" linking
  to `/?bell=1` (opens the inbox).
- **Where the bell goes:** `<span data-bgw-bell></span>` (homepage `.top-right`, shop header, `/me/`), otherwise
  `account.js` adds it at the end of `nav[aria-label="Site"]` (guides, tips, question, about, pass...).
  Not on `/admin/`, `/a/`, `/join/` or `/play/`.
- **Who gets it:** everyone, guests only, members only, everyone without the Wordezy Ladder Pass
  (`ladder_has_pass`), or one member. Visitors with no account yet see the everyone/guests messages; what they've
  read is kept in their browser (`bgw-bell-read`), and no guest account is made just for the bell.
- **Admin:** `/admin/#messages`: write (title 80, text 400, button text 30, link `/...` or `https://...`), pick who
  gets it, send now or schedule, how long it stays (default 7 days), preview; the list shows reached (it was in their
  bell), opened, tapped, and Stop. Suggest at most one offer a week.
- **Tracking:** buttons that point at bgameworld.com get `utm_source=site&utm_medium=bell&utm_content=bell-<id>`
  (and `utm_campaign=ladder-pass` for `/pass/`), so Pass sales from the bell show in Ladder Pass as
  "Notification bell (message N)".
- **Database (migration `notification_bell`):** `bell_messages`, `bell_reads`; `bell_inbox`, `bell_open`,
  `bell_click`, `admin_bell_send`, `admin_bell_list`, `admin_bell_stop` (`bell_live_for` is internal).
- **Next (phase 2):** a bell in each game's own top bar (13 game repos), and replies from players.

## Word Ladder Solver (live since 31 Dec 2026, a trial for Google search)

- **What:** `/word-ladder-solver/`: type two words of 3 to 6 letters, get the shortest ladder, how many shortest ladders
  there are ("Show another"), copy, and a shareable `?from=&to=` address. Below it: popular ladders, how it works, what
  the word web looks like, tips, FAQ. AdSense Auto ads in the head like the tips pages.
- **Why:** a first test of pages that answer searches people make ("word ladder solver"); Pinterest brings almost all
  visitors and Google almost none. Judge it in Search Console after about 8 weeks before making more tools.
- **Words:** `word-ladder-solver/words-N.json` = `valid` (any start or end word) and `core` (everyday words that steps
  may use, most common first, the biggest connected web only). Built by `tools/solver/build_lists.py` from
  dolph/dictionary `popular.txt` and hermitdave FrequencyWords `en_50k.txt`, with the game's blocklists plus a stricter
  one. Steps go through `core`; if that can't join the words, rarer `valid` words are allowed and shown dashed.
  These lists are separate from the game's, so changing them doesn't move the daily puzzles.
- **Links in:** homepage footer, the Wordezy Ladder guide FAQ, both ladder tips articles. Links out tagged `?ref=solver`
  / `?ref=solver-box`.

## Wordezy Ladder Pass (live since 25 Dec 2026)

Called "Wordezy Ladder Pass" everywhere customers see it ("the Pass" on short buttons); code and tables say `ladder_pass`.


- **What:** $4.99 once, sold through Gumroad, unlocks unlimited extra ladders in Word Ladder. The daily
  ladder and every Pin ladder stay free; without a pass a player gets one extra ladder a day.
- **Library:** `tools/ladder/library.py` builds the ladders (related pairs, routes from the game's own word
  web, no blocked words, 3–7 moves). Its output is the paid content: keep it out of this public repo; it
  lives in the database table `ladder_library`. Check every ladder with the game's code before loading.
- **Database** (applied, migration `ladder_pass`): `ladder_library`, `ladder_passes`, `ladder_pass_claims`,
  `ladder_plays`, `ladder_pass_settings` (`permalink` = `vuouo`, set), functions
  `ladder_pass_status`, `ladder_next`, `ladder_finish`, `ladder_pass_claim`, and a trigger on `shop_sales`
  that turns a pass on from the claim code in the Gumroad link (`url_params[claim]`) or off on refund.
  A pass bought with the same email as a member's account is attached when they're next seen.
- **Game:** wordezy-ladder main (merged from `ladder-plus`: tap-to-change moves, moves-to-go line, hints in steps,
  unsuitable words out of the everyday lists, the "Play another ladder" card). Any change to the word
  lists shifts which daily puzzle each date gets, so ship such changes just after midnight UTC.
- **Gumroad product:** https://bodeolaoye.gumroad.com/l/vuouo, license keys on,
  product_id `RBYbxnptXod2QgrVWBazqw==` (for `/v2/licenses/verify`; not a secret).
- **Site:** `/pass/` (in the sitemap, `PASS.permalink` = `vuouo`), and `bgwAccount.rpcAsPlayer` /
  `bgwAccount.email` in `account.js`. The pass page has no ads, like the shop.
- **Promotion:** in the game, a note in the "Play another ladder" card for everyone who finishes ("N ladders
  today!" from 3 on) and an "Unlimited" link in the top bar for players without a pass (left out under 340 px wide);
  a card at the top of `/shop/`; Pins on the shop board, one a day at 15:00 UTC (`tools/social/pass_pins.py <round>`,
  game `pass`; `shop_pins.py` keeps them): round 1 s061–s065 (25–29 Dec), round 2 New Year s066–s071 (31 Dec–5 Jan).
  Check every ladder on a Pin with the game's own `getLinkPuzzle` before using it. Links are tagged `utm_campaign=ladder-pass`
  with `utm_content` = the spot (`end-card`, `locked-card`, `top-bar`, `shop-card`, or the Pin id).
  On the site (Dec 2026): a blue Pass ticket on every game's finish card (`account.js` `passPromo`, first thing
  after "Nice one!" for Word Ladder, after the next-game link elsewhere; it replaces the shop promo, and is left
  out for pass holders or when the status check fails), a closable banner above the home page's featured row
  (`#passBar`, hidden 3 days after closing and for pass holders), and a box on `/games/wordezy-ladder/`.
  Spots: `finish-ladder`, `finish-<art>`, `home-banner`, `guide`. Every ad can be closed or scrolled past:
  no locked screens (AdSense rules).
  **Admin:** `/admin/#pass` ("Ladder Pass") reads `admin_pass_stats(p_days)` (migration `admin_pass_stats`):
  passes, revenue, Pass page visits by ad spot (with who then opened checkout / bought), the free-to-buyer funnel, daily charts.

## Challenge a friend (Wordezy Ladder, turn by turn)

- **How it works:** after any finished ladder, "Challenge a friend" makes a short link (`/play/wordezy-ladder/?c=K7P2Q`,
  tagged `utm_medium=challenge`). Friends see the sender's score, play once (hints cost a move), then get a
  head-to-head card and the challenge's ranking, with "Challenge back" (a fresh ladder to send back), "Pass it on"
  and "Play today's ladder". A daily challenge opened the same day is played as the real daily. Senders see a
  small card in the game when friends take their challenges.
- **Database:** `ladder_challenges`, `ladder_challenge_results` (one go per player), `ladder_challenge_views`;
  functions `ladder_challenge_create/get/submit/updates`, `admin_challenge_stats`. Nicknames are filtered
  (`ladder_clean_name`); 30 challenges per player a day; no score below par.
- **Code:** `src/lib/challenge.ts` and `src/components/Challenge.tsx` in wordezy-ladder; the link preview title is
  set in this repo's `src/play.js`; the admin numbers are in Engagement → "Ladder challenges".
- **Next, if it works** (aim: 5% of ladder finishers send one, 30% of opened challenges finished): live races
  (friend rooms over Supabase Realtime), then a preview picture for challenge links.

## Rules

- No tokens, keys or passwords in the repo or in chat. Secrets go into Cloudflare only, entered by the owner.
- The repo is public and its files are served: never commit paid PDFs, private emails or anyone's personal data.
  The public contact address is bgameworld01@gmail.com.
- Facebook, Instagram, YouTube: no links in captions. The link goes in the first comment (`src/fblink.js`).
- Pinterest: each account gets its own content; no identical Pins across accounts. Only the main account has
  bgameworld.com verified.
- Mr. Bean fan page: it's labelled a fan page; never repost Mr. Bean pictures or clips (copyright). Its puzzles
  lead straight to the game, with no answer page.
- Don't draw other brands' logos (Pinterest, Facebook...).
- Don't get around robots or bot blocks on any site.
- AdSense: nothing that pops up and blocks content before people can play. Ads are Auto ads only (no fixed ad
  units). The script is in each content page's `<head>` (homepage, guides, tips, daily question). The games at
  `/play/` have no ad code for now: Google asks for ads to be kept at least 150 px from game play and out of game
  interfaces, and Auto ads place themselves. Once AdSense approves the site, ads on game pages should be a fixed
  unit in the About section below the game, well away from the board and keyboard. The shop and the info pages
  (about, contact, privacy, terms) stay ad-free on purpose. Vignette ads should be off in AdSense.
- Etsy: never suggest listing the shop under another country.
- Ask before launching anything new.

## Lessons from bugs

- **Android players couldn't press Enter** (16–20 Dec). The About section added under each game started at the
  bottom of the screen (`#root` had `height:100%`) and covered the bottom keyboard row on short Android screens.
  Fixed with `#root { min-height: 100% }`. Test every game page at 360 x 560 before shipping layout changes.
- **Guests' finishes went unrecorded** in six games: `bgw:finished` only fired for players with a name. Every game
  must fire it for everyone.
- **"Sign-up email couldn't be sent"** was people typing the sample address; the forms now refuse sample addresses.
- A cold admin query can take ~7 s; the database cuts queries off at 8 s.

## Open items

- Facebook link comments need a page token with `pages_manage_engagement`; YouTube may need reconnecting. The admin
  page shows these errors when they happen.
- Pinterest accounts 2–5: check with the owner that their Pins are live, and what Analytics shows.
- Branch `warmezy-daily` (Warmezy in the Daily Challenge every day) is waiting: it needs the current definition of
  `public.daily_seven_games` (`select pg_get_functiondef('public.daily_seven_games'::regproc);`).
- Shorts and the fan page's poll card need a Bold Pop style before the batch after 5 Jan (see steps 3 and 6).
- Pinterest video Pins run in sandbox until Pinterest approves the app for Standard access.
