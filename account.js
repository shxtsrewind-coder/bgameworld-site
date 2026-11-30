/* BGameWorld across every game. Loaded by visit.js on bgameworld.com and on
   every game site.

   1. Welcome: a new player, arriving on any page from any link, is asked once
      (for all BGameWorld sites, not per game) to make a free BGameWorld
      account or play as a guest. Accounts are made only on bgameworld.com/join/.
   2. Play next: when a game is finished (each game fires a "bgw:finished"
      event), suggest three other games, today's Daily Challenge first. Guests also
      get a link to save their progress.
   3. Someone who started signing up but hasn't tapped the email link gets a
      small daily reminder. */
(function () {
  if (window.__bgwAccount) return;
  window.__bgwAccount = true;
  if (/^\/(join|admin|a)\//.test(location.pathname)) return;

  var SB_URL = "https://hkcvtoozpeybwehqtiif.supabase.co";
  var SB_KEY = "sb_publishable_CGTFNipWN_1IeG28m4upSg_n2HSsGai";
  var SITE = "https://bgameworld.com";
  var DAY = 864e5;

  // art id (same as on bgameworld.com), name, address, artwork, colour
  var GAMES = [
    ["wordezy", "Wordezy", "https://wordezy.bgameworld.com", "wordezy", "Guess the daily word in six tries."],
    ["wordsearch", "Wordezy Search", "https://wordezysearch.bgameworld.com", "wordezy-search", "Find the hidden words."],
    ["scramble", "Wordezy Scramble", "https://wordezyscramble.bgameworld.com", "wordezy-scramble", "Unscramble five words."],
    ["ladder", "Wordezy Ladder", "https://wordezyladder.bgameworld.com", "wordezy-ladder", "Change one letter at a time."],
    ["warmezy", "Warmezy", "https://warmezy.bgameworld.com", "warmezy", "Find the secret word by meaning."],
    ["letterezy", "Letterezy", "https://letterezy.bgameworld.com", "letterezy", "Spell words from a bag of letters."],
    ["lingoezy", "Lingoezy", "https://lingoezy.bgameworld.com", "lingoezy", "Dodge the false friends."],
    ["sortezy", "Sortezy", "https://sortezy.bgameworld.com", "sortezy", "Pour until every tube is one colour."],
    ["linkezy", "Linkezy", "https://linkezy.bgameworld.com", "linkezy", "Join the dots without crossing."],
    ["mergezy", "Mergezy", "https://mergezy.bgameworld.com", "mergezy", "Join three to merge them up."],
    ["timeguess", "When & Where", "https://whenandwhere.bgameworld.com", "when-and-where", "Date and place a real photo."],
  ].map(function (g) { return { art: g[0], name: g[1], url: g[2], guide: g[3], line: g[4] }; });
  var current = GAMES.filter(function (g) { return g.url.indexOf("//" + location.hostname) > 0; })[0];

  function store(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; }
  }
  function cookie(name) {
    var pre = name + "=", parts = document.cookie.split("; ");
    for (var i = 0; i < parts.length; i++) if (parts[i].indexOf(pre) === 0) return parts[i].slice(pre.length);
    return null;
  }
  function setCookie(name, val, maxAge) {
    var dom = /(^|\.)bgameworld\.com$/.test(location.hostname) ? "; Domain=.bgameworld.com" : "";
    document.cookie = name + "=" + val + dom + "; Path=/; Max-Age=" + maxAge + "; SameSite=Lax; Secure";
  }
  function session() {
    var raw = "", v;
    for (var i = 0; (v = cookie("bgw-auth." + i)) !== null; i++) raw += v;
    if (raw) raw = decodeURIComponent(raw); else { try { raw = localStorage.getItem("bgw-auth") || ""; } catch (e) { /* none */ } }
    try { return JSON.parse(raw); } catch (e) { return null; }
  }
  function token() {
    var s = session();
    return s && s.access_token && s.expires_at * 1000 > Date.now() + 15000 ? s.access_token : null;
  }
  function registered() { var s = session(); return !!(s && s.user && !s.user.is_anonymous); }
  function status() {
    var t = token();
    if (!t) return Promise.resolve(null);
    return fetch(SB_URL + "/rest/v1/rpc/bgw_guest_status", {
      method: "POST", body: "{}",
      headers: { "Content-Type": "application/json", apikey: SB_KEY, Authorization: "Bearer " + t },
    }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function joinUrl(mode) {
    return SITE + "/join/?" + (mode === "login" ? "mode=login&" : "") + "next=" + encodeURIComponent(location.href.split("#")[0]);
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // ---------- one panel at a time, in a shadow root so game styles can't touch it ----------
  var host = null;
  var CSS = ":host{all:initial}" +
    "*{box-sizing:border-box}" +
    ".back{position:fixed;inset:0;z-index:2147483000;background:rgba(12,6,22,.62);display:flex;align-items:center;justify-content:center;padding:16px;font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#15171a;animation:fade .2s ease-out}" +
    ".back.sheet{background:none;align-items:flex-end;pointer-events:none;padding:0 12px 12px}" +
    "@keyframes fade{from{opacity:0}}@keyframes up{from{transform:translateY(24px);opacity:0}}" +
    ".card{pointer-events:auto;position:relative;width:100%;max-width:420px;background:#fff;border-radius:20px;padding:24px 20px 18px;box-shadow:0 24px 70px rgba(0,0,0,.35);max-height:calc(100vh - 24px);overflow:auto;animation:up .28s ease-out;text-align:center}" +
    ".x{position:absolute;top:8px;right:8px;width:36px;height:36px;border:0;border-radius:50%;background:none;font-size:22px;line-height:1;color:#6b717c;cursor:pointer}" +
    ".logo{width:128px;height:auto;display:block;margin:0 auto 10px}" +
    "h2{margin:0 0 6px;font-size:21px;line-height:1.25}" +
    "p{margin:0 0 14px;color:#3f444d}" +
    "ul{list-style:none;margin:0 0 16px;padding:0;text-align:left;display:grid;gap:5px}li{position:relative;padding-left:24px;color:#3f444d;font-size:14.5px}li:before{content:'\\2713';position:absolute;left:3px;color:#1e7d4a;font-weight:800}" +
    "a.primary,button.primary{display:block;width:100%;padding:13px;border:0;border-radius:12px;background:linear-gradient(90deg,#8b3dff,#d946ef);color:#fff;font:inherit;font-weight:700;text-decoration:none;cursor:pointer;margin-bottom:8px}" +
    "a.secondary{display:block;padding:12px;border-radius:12px;border:1px solid #d5d8de;color:#15171a;font-weight:600;text-decoration:none;margin-bottom:4px}" +
    "button.link,a.link{border:0;background:none;color:#5b6170;font:inherit;font-size:14px;text-decoration:underline;cursor:pointer;padding:8px;display:inline-block}" +
    ".games{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:4px 0 14px}" +
    ".g{display:block;text-decoration:none;color:#15171a;font-size:13px;font-weight:700;line-height:1.2}" +
    ".g img{display:block;width:100%;aspect-ratio:5/7;object-fit:cover;border-radius:12px;background:#24123a;margin-bottom:6px}" +
    ".g .tag{display:block;font-size:11px;font-weight:700;color:#a1460f;margin-top:2px}" +
    ".save{border-top:1px solid #eceef2;margin-top:4px;padding-top:12px;font-size:14px;color:#3f444d}" +
    ".save a{color:#7c2fe0;font-weight:700}" +
    "@media (prefers-color-scheme:dark){.card{background:#1d1229;color:#f5f0fc}p,li,.save{color:#cdc1e2}.g{color:#f5f0fc}a.secondary{color:#f5f0fc;border-color:#3d2b55}.save{border-color:#33244a}.save a{color:#d8b4fe}button.link,a.link,.x{color:#a797c2}.g .tag{color:#ffb86b}}";

  function close() { if (host) host.remove(); host = null; }
  function open(html, opts, wire) {
    close();
    host = document.createElement("div");
    host.setAttribute("data-bgw", "account");
    var root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
    root.innerHTML = "<style>" + CSS + "</style><div class='back" + (opts.sheet ? " sheet" : "") + "'><div class='card' role='dialog' aria-modal='" + !opts.sheet + "' aria-label='" + esc(opts.label) + "'>" +
      "<button class='x' type='button' aria-label='Close'>&times;</button>" + html + "</div></div>";
    document.body.appendChild(host);
    var dismiss = function () { if (opts.onClose) opts.onClose(); close(); };
    root.querySelector(".x").onclick = dismiss;
    if (!opts.sheet) root.querySelector(".back").onclick = function (e) { if (e.target === e.currentTarget) dismiss(); };
    var onKey = function (e) { if (e.key === "Escape" && host) { document.removeEventListener("keydown", onKey); dismiss(); } };
    document.addEventListener("keydown", onKey);
    if (wire) wire(root, dismiss);
    var first = root.querySelector("a.primary,button.primary");
    if (first && !opts.sheet) setTimeout(function () { first.focus(); }, 50);
  }

  // ---------- 1. welcome, once for all BGameWorld sites ----------
  function welcomed() { return cookie("bgw-welcomed") === "1" || store("bgw-welcomed") === "1"; }
  function markWelcomed() { setCookie("bgw-welcomed", "1", 60 * 60 * 24 * 365); store("bgw-welcomed", "1"); }
  function welcome() {
    open(
      "<img class='logo' src='" + SITE + "/logo.webp' alt='BGameWorld'>" +
      "<h2>Welcome to BGameWorld</h2>" +
      "<p>" + (current ? esc(current.name) + " is one of our free daily games. " : "Free daily puzzles, new every day. ") + "Make one free account for all of them:</p>" +
      "<ul><li>Play the members-only Daily Challenge and build a streak</li><li>Your name on every game's leaderboard</li><li>Your progress saved on every device</li></ul>" +
      "<a class='primary' href='" + joinUrl() + "'>Create free account</a>" +
      "<a class='secondary' href='" + joinUrl("login") + "'>I already have an account</a>" +
      "<button class='link' type='button' data-guest>Play as a guest</button>",
      { label: "Welcome to BGameWorld", onClose: markWelcomed },
      function (r, dismiss) { r.querySelector("[data-guest]").onclick = dismiss; r.querySelectorAll("a").forEach(function (a) { a.addEventListener("click", markWelcomed); }); }
    );
  }

  // ---------- 2. play next ----------
  function pick(st) {
    var seven = (st && st.seven) || [], today = (st && st.today) || [];
    var cand = GAMES.filter(function (g) { return !current || g.art !== current.art; });
    function score(g) {
      var s = Math.random();
      if (today.indexOf(g.art) < 0) s += 2;          // not played today
      if (seven.indexOf(g.art) >= 0) s += 1.5;       // in today's Daily Challenge
      return s;
    }
    return cand.map(function (g) { return [score(g), g]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, 3).map(function (x) { return x[1]; });
  }
  // Record every finished game, guests included (most games only save results
  // for players with a name, so guest play would otherwise be invisible).
  // When & Where has its own login (a separate database), so its players have no
  // BGameWorld id. Give them a quiet guest id, kept only in this browser, so each
  // finish counts as one player in the admin totals. Other games don't use this.
  function wnwToken() {
    var s = null;
    try { s = JSON.parse(store("bgw-wnw-guest") || "null"); } catch (e) { s = null; }
    if (s && s.access_token && s.expires_at * 1000 > Date.now() + 15000) return Promise.resolve(s.access_token);
    var h = { "Content-Type": "application/json", apikey: SB_KEY };
    var req = s && s.refresh_token
      ? fetch(SB_URL + "/auth/v1/token?grant_type=refresh_token", { method: "POST", headers: h, body: JSON.stringify({ refresh_token: s.refresh_token }) })
      : fetch(SB_URL + "/auth/v1/signup", { method: "POST", headers: h, body: "{}" });
    return req.then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (!j || !j.access_token) { try { localStorage.removeItem("bgw-wnw-guest"); } catch (e) {} return null; }
      store("bgw-wnw-guest", JSON.stringify({
        access_token: j.access_token, refresh_token: j.refresh_token,
        expires_at: j.expires_at || Math.floor(Date.now() / 1000) + (j.expires_in || 3600),
      }));
      return j.access_token;
    }).catch(function () { return null; });
  }
  function logFinish(e) {
    var game = e && e.detail && e.detail.game;
    if (!game) return;
    function send(t) {
      var h = { "Content-Type": "application/json", apikey: SB_KEY };
      if (t) h.Authorization = "Bearer " + t;
      fetch(SB_URL + "/rest/v1/rpc/log_finish", {
        method: "POST", keepalive: true, headers: h, body: JSON.stringify({ p_game: game, p_site: location.hostname }),
      }).catch(function () {});
    }
    var t = token();
    if (!t && game === "timeguess") wnwToken().then(send); else send(t);
  }
  window.addEventListener("bgw:finished", logFinish);

  var lastFinish = 0;
  var MINUTES = { wordezy: 3, wordsearch: 5, scramble: 3, ladder: 2, warmezy: 4, letterezy: 4, lingoezy: 2, sortezy: 3, linkezy: 2, mergezy: 5, timeguess: 3 };
  var NEXT_CSS =
    ".done{display:flex;align-items:center;gap:14px;margin:2px 0 16px;text-align:left}.done .em{font-size:40px;line-height:1}.done h2{margin:0;font-size:22px}.done p{margin:2px 0 0;font-size:14px}" +
    "a.next{display:flex;align-items:center;gap:14px;text-align:left;text-decoration:none;color:#2c3340;background:#fffaeb;border:1.5px solid #fbe7a8;border-radius:22px;padding:14px 16px;transition:transform .15s,box-shadow .15s}" +
    "a.next:hover,a.next:focus-visible{transform:translateY(-2px);box-shadow:0 10px 24px -12px rgba(180,130,0,.6);outline:none}" +
    "a.next img{width:58px;height:58px;border-radius:14px;object-fit:cover;flex:none;background:#24123a}" +
    "a.next b{display:block;font-size:19px;font-weight:800}a.next small{display:block;font-size:14px;color:#6a6f7a;margin-top:2px}a.next .arr{margin-left:auto;font-size:22px;color:#2c3340}" +
    ".acts{display:flex;justify-content:center;gap:14px;margin:18px 0 16px}" +
    ".act{display:flex;flex-direction:column;align-items:center;gap:6px;background:none;border:0;padding:0;font:inherit;font-size:12.5px;color:#4a5262;text-decoration:none;cursor:pointer}" +
    ".act i{display:grid;place-items:center;width:52px;height:52px;border-radius:50%;background:#f1f2f4;font-style:normal;transition:background .15s}.act:hover i{background:#e5e7eb}.act svg{width:22px;height:22px;fill:#2c3340}" +
    ".prog{display:flex;align-items:center;gap:14px;text-align:left;background:#f0f4fa;border:1.5px solid #d5e0f0;border-radius:20px;padding:12px 14px;text-decoration:none;color:#2c3340}" +
    ".prog img{width:52px;height:52px;border-radius:50%;flex:none;background:#14183a}.prog .t{flex:1;display:block}.prog .bar,.prog small{display:block}.prog b{display:block;font-size:15.5px;font-weight:800}" +
    ".prog .bar{height:8px;border-radius:99px;background:#dfe3ea;margin:7px 0 5px;overflow:hidden}.prog .bar u{display:block;height:100%;border-radius:inherit;background:#1d64c8;text-decoration:none}" +
    ".prog small{font-size:13px;color:#5b6170}" +
    ".also{margin:12px 0 0;font-size:13px;color:#6a6f7a}.also a{color:#2c3340;font-weight:700}" +
    "@media (prefers-color-scheme:dark){a.next{background:#2b2414;border-color:#5a4a1c;color:#f5f0fc}a.next small{color:#cbbf9f}a.next .arr{color:#f5f0fc}" +
    ".act{color:#cdc1e2}.act i{background:#2c2240}.act:hover i{background:#3a2d55}.act svg{fill:#f5f0fc}" +
    ".prog{background:#1b2236;border-color:#2c3a5c;color:#f5f0fc}.prog .bar{background:#2c3550}.prog small,.also{color:#a9b3c8}.also a{color:#f5f0fc}}";
  var ICON = {
    share: "<svg viewBox='0 0 24 24'><path d='M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.2-2.9-2.8-2.9z'/></svg>",
    trophy: "<svg viewBox='0 0 24 24'><path d='M19 5h-2V3H7v2H5c-1.1 0-2 .9-2 2v1c0 2.6 1.9 4.7 4.4 5 .6 1.5 2 2.7 3.6 3v3H8v2h8v-2h-3v-3c1.6-.3 3-1.5 3.6-3 2.5-.3 4.4-2.4 4.4-5V7c0-1.1-.9-2-2-2zM5 8V7h2v3.8C5.8 10.4 5 9.3 5 8zm14 0c0 1.3-.8 2.4-2 2.8V7h2v1z'/></svg>",
    seven: "<svg viewBox='0 0 24 24'><path d='M19 4h-1V2h-2v2H8V2H6v2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 16H5V10h14v10zm0-12H5V6h14v2z'/></svg>",
    home: "<svg viewBox='0 0 24 24'><path d='M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z'/></svg>",
  };

  function playNext(e) {
    // A game can show its own next step (Word Ladder offers today's ladder after a puzzle from a Pin).
    if (e && e.detail && e.detail.quiet) return;
    if (Date.now() - lastFinish < 10000) return; // one card per finish
    lastFinish = Date.now();
    var guest = !registered();
    status().then(function (st) {
      setTimeout(function () {
        if (document.querySelector('[role="dialog"][aria-modal="true"]') && !host) return; // the game's own dialog is up
        var seven = (st && st.seven) || sevenToday(), today = (st && st.today) || [];
        if (current && today.indexOf(current.art) < 0) today = today.concat(current.art); // the game they just finished
        var picks = pick({ seven: seven, today: today }), next = picks[0];
        var doneSeven = seven.filter(function (a) { return today.indexOf(a) >= 0; }).length;
        var inSeven = next && seven.indexOf(next.art) >= 0 && today.indexOf(next.art) < 0;
        var shareUrl = (current ? current.url : SITE) + "/?ref=share";
        open(
          "<div class='done'><span class='em' aria-hidden='true'>&#127881;</span><div><h2>Nice one!</h2><p>" +
            (current ? "Today's " + esc(current.name) + " is done." : "Puzzle done.") + " Keep going?</p></div></div>" +
          (next ? "<a class='next' href='" + next.url + "/'><img src='" + SITE + "/art/" + next.guide + "-poster.webp' alt=''>" +
            "<span><b>Play " + esc(next.name) + "</b><small>" + (MINUTES[next.art] || 3) + " min" + (inSeven ? " &middot; Daily Challenge" : "") + "</small></span><span class='arr' aria-hidden='true'>&rarr;</span></a>" : "") +
          "<div class='acts'>" +
            "<button type='button' class='act' data-share><i>" + ICON.share + "</i>Share</button>" +
            "<button type='button' class='act' data-board><i>" + ICON.trophy + "</i>Leaderboard</button>" +
            "<a class='act' href='" + SITE + "/#challenge'><i>" + ICON.seven + "</i>Daily Challenge</a>" +
            "<a class='act' href='" + SITE + "/'><i>" + ICON.home + "</i>Home</a>" +
          "</div>" +
          "<a class='prog' href='" + (guest ? joinUrl() : SITE + "/#challenge") + "'><img src='" + SITE + "/icon.webp' alt=''>" +
            "<span class='t'><b>" + (doneSeven >= seven.length ? "Daily Challenge complete!" : "Today's Daily Challenge") + "</b>" +
            "<span class='bar'><u style='width:" + Math.round(doneSeven / (seven.length || 3) * 100) + "%'></u></span>" +
            "<small>" + doneSeven + " / " + (seven.length || 3) + " games played" + (guest ? " &middot; join free to keep your streak" : "") + "</small></span></a>" +
          (picks.length > 1 ? "<p class='also'>Or try " + picks.slice(1).map(function (g) { return "<a href='" + g.url + "/'>" + esc(g.name) + "</a>"; }).join(" or ") + "</p>" : ""),
          { label: "Play next" },
          function (r, dismiss) {
            r.querySelector(".card").insertAdjacentHTML("afterbegin", "<style>" + NEXT_CSS + "</style>");
            r.querySelector("[data-board]").onclick = function () {
              dismiss();
              var el = document.getElementById("leaderboard");
              if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); else location.href = SITE + "/#challenge";
            };
            r.querySelector("[data-share]").onclick = function () {
              var b = this, text = "I just played " + (current ? current.name : "today's puzzle") + " on BGameWorld. Free daily puzzles:";
              if (navigator.share) navigator.share({ title: "BGameWorld", text: text, url: shareUrl }).catch(function () {});
              else if (navigator.clipboard) navigator.clipboard.writeText(text + " " + shareUrl).then(function () { b.lastChild.textContent = "Copied!"; });
            };
          }
        );
      }, 2200); // let them see their result first
    });
  }
  window.addEventListener("bgw:finished", playNext);

  // ---------- 3. unconfirmed sign-up reminder ----------
  function reminder(email) {
    store("bgw-remind", String(Date.now()));
    open(
      "<h2>Finish signing up</h2>" +
      "<p>We sent a link to <b>" + esc(email) + "</b>. Tap it to finish your BGameWorld account. Check your spam folder too.</p>" +
      "<a class='primary' href='" + SITE + "/join/?next=" + encodeURIComponent(location.href.split("#")[0]) + "'>Send it again or change email</a>" +
      "<button class='link' type='button' data-ok>Later</button>",
      { label: "Finish signing up", sheet: true },
      function (r, dismiss) { r.querySelector("[data-ok]").onclick = dismiss; }
    );
  }

  // ---------- more games: a showcase every game places with <div data-bgw-more-games> ----------
  // The game's own plain links stay inside the element as a fallback; this
  // draws over them in a shadow root, so the game's styles can't clash.
  var SEVEN_POOL = ["wordezy", "wordsearch", "scramble", "ladder", "warmezy", "letterezy", "sortezy", "mergezy"];
  function fnv(str) { var h = 2166136261; for (var i = 0; i < str.length; i++) { h = (h ^ str.charCodeAt(i)) >>> 0; h = Math.imul(h, 16777619) >>> 0; } return h; }
  function sevenToday() {
    var d = new Date().toISOString().slice(0, 10);
    return SEVEN_POOL.map(function (a) { return [fnv(d + ":" + a), a]; }).sort(function (x, y) { return x[0] - y[0] || (x[1] < y[1] ? -1 : 1); }).slice(0, 3).map(function (x) { return x[1]; });
  }
  var HOOK = {
    wordezy: "Guess today's 5-letter word in 6 tries", wordsearch: "Find every hidden word on today's board",
    scramble: "Unscramble five words against the clock", ladder: "Turn one word into another, a letter at a time",
    warmezy: "Find the secret word by how close each guess is", letterezy: "Spell big words from a bag of letters",
    lingoezy: "Spot the right translation, dodge the traps", sortezy: "Pour the colours until every tube matches",
    linkezy: "Join the dots without crossing a line", mergezy: "Merge three of a kind to climb higher",
    timeguess: "Guess when and where a real photo was taken",
  };
  var MORE_CSS = ":host{all:initial;display:block;width:100%}" +
    "*{box-sizing:border-box}" +
    ".panel{font:15px/1.4 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#1d1530;text-align:left;border-radius:22px;padding:20px 16px 16px;margin:8px 0 4px;" +
    "background:linear-gradient(160deg,#fff7e6 0%,#fde9f6 45%,#ece6ff 100%);box-shadow:0 10px 30px -14px rgba(90,40,160,.45),inset 0 0 0 1px rgba(120,60,200,.15)}" +
    ".kick{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#a1401b}" +
    ".kick i{font-style:normal;display:inline-block;animation:tw 1.6s ease-in-out infinite}@keyframes tw{50%{transform:scale(1.35) rotate(15deg)}}" +
    "h3{margin:6px 0 2px;font-size:22px;line-height:1.15;font-weight:900;letter-spacing:-.01em}" +
    ".sub{margin:0 0 14px;color:#5b4f6e;font-size:14px}" +
    ".seven{display:flex;align-items:center;gap:10px;text-decoration:none;color:#fff;border-radius:14px;padding:11px 14px;margin:0 0 14px;font-weight:700;font-size:14px;" +
    "background:linear-gradient(90deg,#7c3aed,#db2777,#f59e0b,#db2777,#7c3aed);background-size:300% 100%;animation:sh 8s ease-in-out infinite alternate;box-shadow:0 6px 18px -8px rgba(219,39,119,.8)}" +
    "@keyframes sh{to{background-position:100% 0}}.seven span{flex:1}.seven b{font-size:18px}" +
    ".grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}@media (min-width:460px){.grid{grid-template-columns:repeat(3,1fr)}}" +
    "a.card{display:flex;flex-direction:column;text-decoration:none;color:inherit;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 14px -8px rgba(40,20,80,.45),0 0 0 1px rgba(40,20,80,.06);transition:transform .18s,box-shadow .18s}" +
    "a.card:hover,a.card:focus-visible{transform:translateY(-3px);box-shadow:0 12px 26px -10px rgba(90,40,160,.55),0 0 0 2px #7c3aed;outline:none}" +
    ".pic{position:relative;aspect-ratio:4/3;background:#24123a;overflow:hidden}.pic img{width:100%;height:100%;object-fit:cover;object-position:center 35%;display:block;transition:transform .3s}" +
    "a.card:hover .pic img{transform:scale(1.06)}" +
    ".badge{position:absolute;left:8px;top:8px;font-size:10.5px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;padding:3px 8px;border-radius:999px;background:#fbbf24;color:#3b2300}" +
    ".badge.done{background:rgba(255,255,255,.9);color:#1e7d4a}" +
    ".body{padding:9px 10px 10px;display:flex;flex-direction:column;gap:3px;flex:1}" +
    ".name{font-weight:800;font-size:14.5px;line-height:1.2}.hook{font-size:12.5px;color:#6a5f7a;line-height:1.3;flex:1}" +
    ".go{margin-top:6px;align-self:flex-start;font-size:12.5px;font-weight:800;color:#fff;background:#1d1530;border-radius:999px;padding:5px 12px}" +
    "a.card:hover .go{background:#7c3aed}" +
    "a.card.played{opacity:.72}" +
    ".all{display:block;text-align:center;margin-top:14px;font-weight:800;color:#5b21b6;text-decoration:none;font-size:14px}.all:hover{text-decoration:underline}" +
    "@media (prefers-color-scheme:dark){.panel{color:#f5f0fc;background:linear-gradient(160deg,#2a1645 0%,#331a3f 50%,#1f1d4a 100%);box-shadow:0 10px 30px -14px rgba(0,0,0,.8),inset 0 0 0 1px rgba(216,180,254,.18)}" +
    ".kick{color:#fbbf24}.sub{color:#cdc1e2}a.card{background:#1d1229;box-shadow:0 0 0 1px rgba(216,180,254,.14)}.hook{color:#b9acd0}.go{background:#a855f7}.all{color:#d8b4fe}}" +
    "@media (prefers-reduced-motion:reduce){.kick i,.seven{animation:none}a.card,.pic img{transition:none}}";

  function renderMore(el) {
    el.setAttribute("data-bgw-done", "1");
    var here = el.getAttribute("data-game") || (current && current.art);
    var root = el.attachShadow ? el.attachShadow({ mode: "open" }) : null;
    if (!root) return; // very old browser: the game's own links stay
    function draw(st) {
      var seven = (st && st.seven) || sevenToday(), today = (st && st.today) || [], member = registered();
      var list = GAMES.filter(function (g) { return g.art !== here; }).map(function (g) {
        var played = today.indexOf(g.art) >= 0, inSeven = seven.indexOf(g.art) >= 0;
        return { g: g, played: played, inSeven: inSeven, rank: (played ? 0 : 4) + (inSeven ? 2 : 0) + Math.random() };
      }).sort(function (a, b) { return b.rank - a.rank; }).slice(0, 6);
      var left = seven.filter(function (a) { return today.indexOf(a) < 0; }).length;
      var strip = member
        ? (left ? "<a class='seven' href='" + SITE + "/#challenge'><b>&#128293;</b><span>Daily Challenge: " + (seven.length - left) + " of " + seven.length + " done. Finish all three to grow your streak.</span>&rsaquo;</a>"
                : "<a class='seven' href='" + SITE + "/#challenge'><b>&#127942;</b><span>Daily Challenge complete! See today's leaderboard.</span>&rsaquo;</a>")
        : "<a class='seven' href='" + joinUrl() + "'><b>&#10022;</b><span>Play the Daily Challenge: 3 games a day. Join free, build a streak.</span>&rsaquo;</a>";
      root.innerHTML = "<style>" + MORE_CSS + "</style><section class='panel' aria-label='More free games'>" +
        "<span class='kick'><i>&#10022;</i> More free puzzles today</span>" +
        "<h3>Play your next game</h3><p class='sub'>New puzzles every day. Free, no download.</p>" + strip +
        "<div class='grid'>" + list.map(function (x) {
          var badge = x.played ? "<span class='badge done'>&#10003; Played</span>" : x.inSeven ? "<span class='badge'>Daily Challenge</span>" : "";
          return "<a class='card" + (x.played ? " played" : "") + "' href='" + x.g.url + "/'>" +
            "<span class='pic'><img src='" + SITE + "/art/" + x.g.guide + "-poster.webp' alt='' loading='lazy'>" + badge + "</span>" +
            "<span class='body'><span class='name'>" + esc(x.g.name) + "</span><span class='hook'>" + esc(HOOK[x.g.art] || x.g.line) + "</span>" +
            "<span class='go'>" + (x.played ? "Play again" : "Play now") + " &#9656;</span></span></a>";
        }).join("") + "</div>" +
        "<a class='all' href='" + SITE + "/'>See all " + GAMES.length + " games on BGameWorld &rarr;</a></section>";
    }
    draw(null);                 // straight away, then again with what they've played today
    status().then(function (st) { if (st) draw(st); });
    window.addEventListener("bgw:finished", function () { setTimeout(function () { status().then(function (st) { if (st) draw(st); }); }, 1500); });
  }
  function findMore() {
    var els = document.querySelectorAll("[data-bgw-more-games]:not([data-bgw-done])");
    for (var i = 0; i < els.length; i++) renderMore(els[i]);
  }
  findMore();
  // Games draw their pages after loading, so watch for the spot to appear (checked at most twice a second).
  var moreTimer = null;
  if (window.MutationObserver) new MutationObserver(function () {
    if (!moreTimer) moreTimer = setTimeout(function () { moreTimer = null; findMore(); }, 500);
  }).observe(document.documentElement, { childList: true, subtree: true });

  // ---------- site menu: a slide-in panel, opened by window.bgwMenu.open() ----------
  var MENU_CSS = ":host{all:initial}*{box-sizing:border-box}" +
    ".back{position:fixed;inset:0;z-index:2147483001;background:rgba(20,16,30,.45);opacity:0;transition:opacity .25s}" +
    ".back.on{opacity:1}" +
    ".panel{position:fixed;z-index:2147483002;top:0;bottom:0;left:0;width:min(370px,90vw);background:#fff;color:#2c3340;display:flex;flex-direction:column;" +
    "font:16px/1.35 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;box-shadow:12px 0 40px rgba(0,0,0,.25);transform:translateX(-104%);transition:transform .3s cubic-bezier(.16,1,.3,1)}" +
    ".panel.on{transform:none}" +
    ".top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:18px 18px 16px;border-bottom:1px solid #e9eaee}" +
    ".acct{display:inline-flex;align-items:center;gap:10px;background:#111;color:#fff;text-decoration:none;font-weight:800;font-size:16px;padding:12px 20px;border-radius:999px}" +
    ".acct svg{width:20px;height:20px;fill:none;stroke:#fff;stroke-width:2}" +
    ".x{width:40px;height:40px;border:0;background:none;border-radius:50%;font-size:28px;line-height:1;color:#6b717c;cursor:pointer}.x:hover{background:#f1f2f4}" +
    ".scroll{flex:1;overflow-y:auto;overscroll-behavior:contain;padding-bottom:24px}" +
    ".sec{display:flex;width:100%;align-items:center;justify-content:space-between;background:none;border:0;border-bottom:1px solid #e9eaee;padding:18px 20px;font:inherit;font-weight:800;font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#2c3340;cursor:pointer}" +
    ".sec i{font-style:normal;transition:transform .2s}.sec[aria-expanded=false] i{transform:rotate(180deg)}" +
    ".games{padding:8px 12px 12px;border-bottom:1px solid #e9eaee}.games[hidden]{display:none}" +
    ".lbl{font-size:12px;font-weight:700;color:#8a909c;text-transform:uppercase;letter-spacing:.06em;margin:10px 8px 6px}" +
    "a.gm{display:flex;align-items:center;gap:12px;padding:7px 8px;border-radius:12px;color:#2c3340;text-decoration:none;font-weight:600;font-size:15.5px}" +
    "a.gm:hover{background:#f6f4ef}a.gm img{width:38px;height:38px;border-radius:10px;object-fit:cover;background:#24123a;flex:none}" +
    "a.gm span{flex:1}a.gm em{font-style:normal;font-size:12px;font-weight:700;color:#1e7d4a}a.gm b{font-size:11px;font-weight:800;color:#a1460f;background:#fff1dc;border-radius:999px;padding:2px 8px}" +
    ".cta{display:flex;align-items:center;justify-content:center;gap:10px;margin:18px 16px 8px;background:#111;color:#fff;text-decoration:none;font-weight:800;font-size:18px;padding:16px;border-radius:999px}" +
    ".cta:hover{background:#2c3340}" +
    "a.it{display:flex;align-items:center;gap:18px;padding:15px 24px;color:#2c3340;text-decoration:none;font-size:18px}" +
    "a.it:hover{background:#f6f4ef}a.it svg{width:24px;height:24px;flex:none;fill:#555c68}" +
    "a.it.hot{background:#fff6ea;color:#e8860c;font-weight:700}a.it.hot svg{fill:#f59e0b}" +
    ".foot{padding:16px 24px 4px;font-size:13px;color:#8a909c}.foot a{color:#8a909c}" +
    "@media (prefers-reduced-motion:reduce){.panel,.back{transition:none}}";
  var MI = {
    user: "<svg viewBox='0 0 24 24'><path d='M15 19c0-2.2-2.7-4-6-4s-6 1.8-6 4'/><circle cx='9' cy='8' r='4'/><path d='M19 8v6M16 11h6'/></svg>",
    flame: "<svg viewBox='0 0 24 24'><path d='M13.5.7s.7 2.6.7 4.8c0 2-1.3 3.7-3.4 3.7-2 0-3.6-1.7-3.6-3.7v-.3C5.2 7.6 4 10.6 4 14c0 4.4 3.6 8 8 8s8-3.6 8-8C20 8.6 17.4 3.8 13.5.7zM11.7 19c-1.8 0-3.2-1.4-3.2-3.1 0-1.6 1-2.8 2.8-3.1 1.8-.4 3.6-1.2 4.6-2.6.4 1.3.6 2.6.6 4 0 2.6-2.1 4.8-4.8 4.8z'/></svg>",
    trophy: ICON.trophy, home: ICON.home,
    chart: "<svg viewBox='0 0 24 24'><path d='M5 9.2h3V19H5zM10.6 5h2.8v14h-2.8zm5.6 8H19v6h-2.8z'/></svg>",
    q: "<svg viewBox='0 0 24 24'><path d='M11 18h2v-2h-2v2zm1-16C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm0 18c-4.4 0-8-3.6-8-8s3.6-8 8-8 8 3.6 8 8-3.6 8-8 8zm0-14c-2.2 0-4 1.8-4 4h2c0-1.1.9-2 2-2s2 .9 2 2c0 2-3 1.8-3 5h2c0-2.3 3-2.5 3-5 0-2.2-1.8-4-4-4z'/></svg>",
    book: "<svg viewBox='0 0 24 24'><path d='M18 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM9 4h2v5l-1-.75L9 9V4zm9 16H6V4h1v9l3-2.25L13 13V4h5v16z'/></svg>",
    bulb: "<svg viewBox='0 0 24 24'><path d='M9 21c0 .5.4 1 1 1h4c.6 0 1-.5 1-1v-1H9v1zm3-19C8.1 2 5 5.1 5 9c0 2.4 1.2 4.5 3 5.7V17c0 .5.4 1 1 1h6c.6 0 1-.5 1-1v-2.3c1.8-1.3 3-3.4 3-5.7 0-3.9-3.1-7-7-7z'/></svg>",
    info: "<svg viewBox='0 0 24 24'><path d='M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10 10-4.5 10-10S17.5 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z'/></svg>",
    chat: "<svg viewBox='0 0 24 24'><path d='M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-7 9h-2V5h2v6zm0 4h-2v-2h2v2z'/></svg>",
  };
  var menuHost = null, menuOpenGames = true;
  function closeMenu() {
    if (!menuHost) return;
    var r = menuHost.shadowRoot || menuHost, h = menuHost;
    r.querySelector(".panel").classList.remove("on"); r.querySelector(".back").classList.remove("on");
    menuHost = null; document.documentElement.style.overflow = "";
    setTimeout(function () { h.remove(); }, 300);
    if (window.bgwMenu.onclose) window.bgwMenu.onclose();
  }
  function openMenu() {
    if (menuHost) return closeMenu();
    var member = registered();
    menuHost = document.createElement("div"); menuHost.setAttribute("data-bgw", "menu");
    var root = menuHost.attachShadow ? menuHost.attachShadow({ mode: "open" }) : menuHost;
    function gameRow(g, today, inChallenge) {
      var played = today.indexOf(g.art) >= 0;
      return "<a class='gm' href='" + g.url + "/'><img src='" + SITE + "/art/" + g.guide + "-poster.webp' alt='' loading='lazy'><span>" + esc(g.name) + "</span>" +
        (played ? "<em>&#10003; Played</em>" : inChallenge ? "<b>Today</b>" : "") + "</a>";
    }
    function draw(st) {
      var three = (st && st.seven) || sevenToday(), today = (st && st.today) || [];
      var challenge = three.map(function (a) { return GAMES.filter(function (g) { return g.art === a; })[0]; }).filter(Boolean);
      var rest = GAMES.filter(function (g) { return three.indexOf(g.art) < 0; });
      var games = root.querySelector(".games");
      if (games) games.innerHTML = "<p class='lbl'>Today's Daily Challenge</p>" + challenge.map(function (g) { return gameRow(g, today, true); }).join("") +
        "<p class='lbl'>All games</p>" + rest.map(function (g) { return gameRow(g, today, false); }).join("");
    }
    root.innerHTML = "<style>" + MENU_CSS + "</style><div class='back'></div>" +
      "<nav class='panel' role='dialog' aria-modal='true' aria-label='Menu'>" +
        "<div class='top'><a class='acct' href='" + (member ? SITE + "/join/" : joinUrl()) + "'>" + MI.user + (member ? "My account" : "Create account") + "</a>" +
        "<button class='x' type='button' aria-label='Close menu'>&times;</button></div>" +
        "<div class='scroll'>" +
          "<button class='sec' type='button' aria-expanded='" + menuOpenGames + "'>Play today's games <i aria-hidden='true'>&#8963;</i></button>" +
          "<div class='games'" + (menuOpenGames ? "" : " hidden") + "></div>" +
          "<a class='cta' href='" + SITE + "/#challenge'>&#11088; Play the Daily Challenge</a>" +
          "<a class='it hot' href='" + SITE + "/#challenge'>" + MI.flame + "Daily Challenge</a>" +
          "<a class='it' href='" + SITE + "/#challenge'>" + MI.trophy + "Challenge leaderboard</a>" +
          "<a class='it' href='" + SITE + "/stats/'>" + MI.chart + "My stats</a>" +
          "<a class='it' href='" + SITE + "/question/'>" + MI.q + "Daily question</a>" +
          "<a class='it' href='" + SITE + "/games/'>" + MI.book + "Game guides</a>" +
          "<a class='it' href='" + SITE + "/tips/'>" + MI.bulb + "Tips</a>" +
          "<a class='it' href='" + SITE + "/about/'>" + MI.info + "About</a>" +
          "<a class='it' href='" + SITE + "/contact/'>" + MI.chat + "Send feedback</a>" +
          "<p class='foot'><a href='" + SITE + "/privacy/'>Privacy</a> &middot; <a href='" + SITE + "/terms/'>Terms</a></p>" +
        "</div></nav>";
    document.body.appendChild(menuHost);
    document.documentElement.style.overflow = "hidden";
    draw(null);
    status().then(function (st) { if (st && menuHost) draw(st); });
    root.querySelector(".x").onclick = closeMenu;
    root.querySelector(".back").onclick = closeMenu;
    root.querySelector(".sec").onclick = function () {
      menuOpenGames = !menuOpenGames; this.setAttribute("aria-expanded", String(menuOpenGames));
      root.querySelector(".games").hidden = !menuOpenGames;
    };
    // links to a part of this page (e.g. #challenge) close the menu first
    root.querySelectorAll("a").forEach(function (l) { l.addEventListener("click", closeMenu); });
    requestAnimationFrame(function () { root.querySelector(".panel").classList.add("on"); root.querySelector(".back").classList.add("on"); root.querySelector(".x").focus(); });
  }
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && menuHost) closeMenu(); });
  window.bgwMenu = { open: openMenu, close: closeMenu, onclose: null };

  // ---------- start ----------
  setTimeout(function () {
    if (registered()) { markWelcomed(); return; }
    if (!welcomed()) return welcome();
    if (Date.now() - Number(store("bgw-remind") || 0) < DAY) return;
    status().then(function (st) { if (st && st.guest && st.pending_email && !host) reminder(st.pending_email); });
  }, location.hostname === "bgameworld.com" ? 1200 : 900);
})();
