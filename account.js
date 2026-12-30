/* BGameWorld across every game. Loaded by visit.js on bgameworld.com and on
   every game site.

   1. Join inside the card: guests sign up without leaving the game. Email, then a
      6-digit code from the email (no link to tap, no password), then a leaderboard
      name. The guest account is upgraded in place, so every game so far is kept.
      Nothing pops up before playing: guests are asked after they finish a game,
      most of all after their first game ever and on the first game of a return day.
   2. Play next: when a game is finished (each game fires a "bgw:finished"
      event), suggest other games (favourites and today's Daily Challenge first).
   3. Someone who started signing up but never finished finds their email already
      filled in, wherever they're asked next, so a fresh code is one tap away.
   4. The daily puzzle email: first-time guests are offered "a new puzzle every day" by email
      (joining is how they confirm the address); other sign-up boxes have an opt-in tick box,
      and members get a one-tap "turn it on" on the finish card. Sent by the site's Worker
      (src/dailymail.js); bgw_set_daily_email turns it on or off.
   Every step of signing up is counted for the admin page (log_signup_step).
   Pages can use window.bgwAccount.join(element, options) to show the same form. */
(function () {
  if (window.__bgwAccount) return;
  window.__bgwAccount = true;

  var SB_URL = "https://hkcvtoozpeybwehqtiif.supabase.co";
  var SB_KEY = "sb_publishable_CGTFNipWN_1IeG28m4upSg_n2HSsGai";
  var SITE = "https://bgameworld.com";

  // art id (same as on bgameworld.com), name, address, artwork, colour
  var GAMES = [
    ["wordezy", "Wordezy", "https://bgameworld.com/play/wordezy/", "wordezy", "Guess the daily word in six tries."],
    ["wordsearch", "Wordezy Search", "https://bgameworld.com/play/wordezy-search/", "wordezy-search", "Find the hidden words."],
    ["scramble", "Wordezy Scramble", "https://bgameworld.com/play/wordezy-scramble/", "wordezy-scramble", "Unscramble five words."],
    ["ladder", "Wordezy Ladder", "https://bgameworld.com/play/wordezy-ladder/", "wordezy-ladder", "Change one letter at a time."],
    ["warmezy", "Warmezy", "https://bgameworld.com/play/warmezy/", "warmezy", "Find the secret word by meaning."],
    ["letterezy", "Letterezy", "https://bgameworld.com/play/letterezy/", "letterezy", "Spell words from a bag of letters."],
    ["lingoezy", "Lingoezy", "https://bgameworld.com/play/lingoezy/", "lingoezy", "Dodge the false friends."],
    ["sortezy", "Sortezy", "https://bgameworld.com/play/sortezy/", "sortezy", "Pour until every tube is one colour."],
    ["linkezy", "Linkezy", "https://bgameworld.com/play/linkezy/", "linkezy", "Join the dots without crossing."],
    ["mergezy", "Mergezy", "https://bgameworld.com/play/mergezy/", "mergezy", "Join three to merge them up."],
    ["timeguess", "When & Where", "https://bgameworld.com/play/when-and-where/", "when-and-where", "Date and place a real photo."],
    ["jigsaw", "Daily Jigsaw", "https://bgameworld.com/play/jigsaw/", "jigsaw", "A new jigsaw puzzle every day."],
    ["slider", "Picture Slider", "https://bgameworld.com/play/slider/", "slider", "Slide the tiles to rebuild the picture."],
  ].map(function (g) { return { art: g[0], name: g[1], url: g[2], guide: g[3], line: g[4] }; });
  // The game this page is: bgameworld.com/play/<game>/ (or, until it redirects, its old address <game>.bgameworld.com).
  var current = GAMES.filter(function (g) {
    return location.pathname.indexOf("/play/" + g.guide + "/") === 0 || location.hostname === g.guide.replace(/-/g, "") + ".bgameworld.com";
  })[0];
  // Stats name each game by its old address (wordezysearch.bgameworld.com), as they always have.
  var SITE_NAME = current ? current.guide.replace(/-/g, "") + ".bgameworld.com" : location.hostname;

  function store(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; }
  }
  function cookie(name) {
    var pre = name + "=", parts = document.cookie.split("; ");
    for (var i = 0; i < parts.length; i++) if (parts[i].indexOf(pre) === 0) return parts[i].slice(pre.length);
    return null;
  }
  var ON_SITE = /(^|\.)bgameworld\.com$/.test(location.hostname);
  function setCookie(name, val, maxAge) {
    document.cookie = name + "=" + val + (ON_SITE ? "; Domain=.bgameworld.com" : "") + "; Path=/; Max-Age=" + maxAge + "; SameSite=Lax; Secure";
  }
  // The shared sign-in (shared-auth.js): one session for every BGameWorld site, in cookies bgw-auth.0, .1, ...
  function session() {
    var raw = "", v;
    for (var i = 0; (v = cookie("bgw-auth." + i)) !== null; i++) raw += v;
    if (raw) { try { raw = decodeURIComponent(raw); } catch (e) { raw = ""; } }
    else { try { raw = localStorage.getItem("bgw-auth") || ""; } catch (e) { /* none */ } }
    try { return JSON.parse(raw); } catch (e) { return null; }
  }
  function writeSession(j) {
    var s = {
      access_token: j.access_token, token_type: j.token_type || "bearer", expires_in: j.expires_in || 3600,
      expires_at: j.expires_at || Math.floor(Date.now() / 1000) + (j.expires_in || 3600), refresh_token: j.refresh_token, user: j.user,
    };
    var value = JSON.stringify(s);
    if (!ON_SITE) { store("bgw-auth", value); return s; }
    var enc = encodeURIComponent(value), n = Math.ceil(enc.length / 3000), i;
    for (i = 0; i < n; i++) setCookie("bgw-auth." + i, enc.slice(i * 3000, (i + 1) * 3000), 60 * 60 * 24 * 400);
    for (i = n; cookie("bgw-auth." + i) !== null; i++) setCookie("bgw-auth." + i, "", 0);
    return s;
  }
  function token() {
    var s = session();
    return s && s.access_token && s.expires_at * 1000 > Date.now() + 15000 ? s.access_token : null;
  }
  function registered() { var s = session(); return !!(s && s.user && !s.user.is_anonymous); }
  function authFetch(path, method, body, bearer, keep) {
    var h = { "Content-Type": "application/json", apikey: SB_KEY };
    if (bearer) h.Authorization = "Bearer " + bearer;
    return fetch(SB_URL + path, { method: method, headers: h, body: body ? JSON.stringify(body) : undefined, keepalive: !!keep })
      .then(function (r) {
        return r.text().then(function (t) { var j = null; try { j = t ? JSON.parse(t) : null; } catch (e) { j = null; } return { ok: r.ok, status: r.status, j: j }; });
      })
      .catch(function () { return { ok: false, status: 0, j: null }; });
  }
  function rpc(name, args, t) {
    t = t || token();
    if (!t) return Promise.resolve(null);
    return authFetch("/rest/v1/rpc/" + name, "POST", args || {}, t).then(function (r) { return r.ok ? r.j : null; });
  }
  // The leaderboards are public: with no session yet, ask with the site key alone.
  function boards() {
    var t = token();
    return authFetch("/rest/v1/rpc/bgw_leaderboards", "POST", {}, t || null).then(function (r) { return r.ok ? r.j : null; });
  }
  var lastStatus = null;
  function status() { return rpc("bgw_guest_status").then(function (st) { if (st) lastStatus = st; return st; }); }
  // A token for this browser's player: the current one, a refreshed one, or a new guest.
  function playerToken() {
    var t = token();
    if (t) return Promise.resolve(t);
    var s = session();
    var fresh = function () {
      return authFetch("/auth/v1/signup", "POST", {}).then(function (r) { return r.ok && r.j && r.j.access_token ? writeSession(r.j).access_token : null; });
    };
    if (!s || !s.refresh_token) return fresh();
    return authFetch("/auth/v1/token?grant_type=refresh_token", "POST", { refresh_token: s.refresh_token }).then(function (r) {
      return r.ok && r.j && r.j.access_token ? writeSession(r.j).access_token : fresh();
    });
  }
  function joinUrl(mode) {
    return SITE + "/join/?" + (mode === "login" ? "mode=login&" : "") + "next=" + encodeURIComponent(location.href.split("#")[0]);
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // Each step of signing up, for the admin page's funnel. The database keeps one of each a day per player and place.
  function logStep(step, place) {
    var t = token();
    if (!t) return;
    authFetch("/rest/v1/rpc/log_signup_step", "POST", { p_step: step, p_place: place || null, p_site: SITE_NAME }, t, true);
  }

  // ---------- one panel at a time, in a shadow root so game styles can't touch it ----------
  var host = null;
  var JOIN_CSS =
    ".join{margin:12px 0 4px;text-align:left;background:linear-gradient(160deg,#f7f1ff,#fdf1f8);border:1.5px solid #e6d6fb;border-radius:18px;padding:16px 16px 14px}" +
    ".join h3{margin:0 0 4px;font-size:18px;line-height:1.25;font-weight:800;color:#1d1530}" +
    ".join p.why{margin:0 0 10px;font-size:14px;line-height:1.45;color:#4a4458}" +
    ".join ul.perk{list-style:none;margin:0 0 12px;padding:0;display:flex;flex-wrap:wrap;gap:6px}" +
    ".join ul.perk li{font-size:12.5px;font-weight:700;color:#4c2a85;background:#fff;border:1px solid #e3d5f8;border-radius:999px;padding:4px 10px}" +
    ".join ul.perk li:before{content:'\\2713  ';color:#1e7d4a}" +
    ".join form{display:flex;gap:8px;flex-wrap:wrap;margin:0}" +
    ".join input{flex:1 1 170px;min-width:0;height:48px;border:1.5px solid #cbbfdc;border-radius:12px;padding:0 12px;font:inherit;font-size:16px;background:#fff;color:#15171a}" +
    ".join input:focus{outline:3px solid #a855f7;outline-offset:1px;border-color:#7c3aed}" +
    ".join input.code{letter-spacing:.28em;text-align:center;font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}" +
    ".join input[type=email]{flex-basis:100%}.join input[type=email]+.go{flex:1 1 100%}" +
    ".join .go{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;height:48px;padding:0 18px;border:0;border-radius:12px;background:linear-gradient(90deg,#8b3dff,#d946ef);color:#fff;font:inherit;font-weight:800;font-size:15.5px;cursor:pointer;text-decoration:none}" +
    ".join .go:disabled{opacity:.6;cursor:default}" +
    ".join a.go{width:100%;margin-top:4px}" +
    ".join .msg{margin:8px 0 0;font-size:13.5px;color:#5b6170;min-height:1px}.join .msg:empty{margin:0}.join .msg.err{color:#b3261e}.join .msg.ok{color:#1e7d4a}" +
    ".join .row{display:flex;gap:14px;flex-wrap:wrap;margin-top:8px}" +
    ".join .row button{border:0;background:none;padding:4px 0;font:inherit;font-size:13.5px;color:#5b6170;text-decoration:underline;cursor:pointer}" +
    ".join .fine{font-size:12.5px;color:#6f6a7c;margin:8px 0 0}" +
    ".join label.opt{display:flex;align-items:center;gap:9px;margin:10px 0 0;font-size:14px;color:#3f2a66;cursor:pointer;line-height:1.3}" +
    ".join label.opt input{flex:none;width:20px;height:20px;min-width:0;padding:0;margin:0;border:0;border-radius:4px;background:none;-webkit-appearance:checkbox;appearance:auto;accent-color:#7c3aed;color-scheme:light}" +
    ".join .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}" +
    ".join.bar{padding:0;background:none;border:0}" +
    ".join .jbar{display:flex;align-items:center;gap:12px;width:100%;text-align:left;font:inherit;font-size:14px;color:#3f2a66;background:linear-gradient(160deg,#f7f1ff,#fdf1f8);border:1.5px solid #e6d6fb;border-radius:16px;padding:12px 14px;cursor:pointer}" +
    ".join .jbar b{color:#6d28d9}.join .jbar span{flex:1}.join .jbar i{font-style:normal;font-size:22px;color:#6d28d9}" +
    "@media (prefers-color-scheme:dark){.join,.join .jbar{background:linear-gradient(160deg,#2a1745,#33193d);border-color:#4b2f6e}.join h3{color:#f5f0fc}" +
    ".join p.why,.join .jbar{color:#d9cdee}.join .jbar b,.join .jbar i{color:#d8b4fe}.join ul.perk li{background:#1d1229;border-color:#4b2f6e;color:#e9d8ff}" +
    ".join input{background:#120b1c;color:#f5f0fc;border-color:#5a4580}.join label.opt{color:#e9d8ff}.join label.opt input{color-scheme:dark}.join .msg,.join .row button,.join .fine{color:#b9acd0}.join .msg.err{color:#ff9b93}.join .msg.ok{color:#5be49b}}";
  var CSS = ":host{all:initial}" +
    "*{box-sizing:border-box}" +
    ".back{position:fixed;inset:0;z-index:2147483000;background:rgba(12,6,22,.62);display:flex;align-items:center;justify-content:center;padding:16px;font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#15171a;animation:fade .2s ease-out}" +
    ".back.sheet{background:none;align-items:flex-end;pointer-events:none;padding:0 12px 12px}" +
    "@keyframes fade{from{opacity:0}}@keyframes up{from{transform:translateY(24px);opacity:0}}" +
    ".card{pointer-events:auto;position:relative;width:100%;max-width:420px;background:#fff;border-radius:20px;padding:24px 20px 18px;box-shadow:0 24px 70px rgba(0,0,0,.35);max-height:calc(100vh - 24px);overflow:auto;animation:up .28s ease-out;text-align:center}" +
    ".x{position:absolute;top:8px;right:8px;width:36px;height:36px;border:0;border-radius:50%;background:none;font-size:22px;line-height:1;color:#6b717c;cursor:pointer}" +
    "h2{margin:0 0 6px;font-size:21px;line-height:1.25}" +
    "p{margin:0 0 14px;color:#3f444d}" +
    "button.link,a.link{border:0;background:none;color:#5b6170;font:inherit;font-size:14px;text-decoration:underline;cursor:pointer;padding:8px;display:inline-block}" +
    JOIN_CSS +
    "@media (prefers-color-scheme:dark){.card{background:#1d1229;color:#f5f0fc}p{color:#cdc1e2}button.link,a.link,.x{color:#a797c2}}";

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
  }

  // ---------- 1. join: email, then the code from the email, then a name ----------
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  // Sample addresses (name@example.com and the like) can never get the code, and the email service refuses them.
  var SAMPLE_RE = /@(?:[^@\s]+\.)?example\.(?:com|org|net)$|@test\.com$|\.(?:test|example|invalid|localhost)$/i;
  var NAME_RE = /^[A-Za-z0-9 _.\-]{2,20}$/;
  var PERKS = ["Profile and badges", "Leaderboards", "Favourite games", "Streak on every device"];
  function errText(r) { var j = (r && r.j) || {}; return String(j.msg || j.message || j.error_description || j.error || ""); }
  function errCode(r) { var j = (r && r.j) || {}; return String(j.error_code || j.code || ""); }
  function friendly(r) {
    var m = errText(r), c = errCode(r);
    if (!r || r.status === 0) return "Couldn't reach BGameWorld. Check your connection and try again.";
    if (c === "over_email_send_rate_limit" || /email rate limit/i.test(m)) return "Lots of people are joining right now. Try again in a few minutes.";
    if (r.status === 429 || /security purposes|seconds|rate limit|too many/i.test(m)) return "Please wait a minute, then try again.";
    if (c === "email_address_invalid" || /invalid.*email|email.*invalid/i.test(m)) return "That email doesn't look right. Check it and try again.";
    return "Something went wrong. Please try again in a moment.";
  }
  function suggestName() {
    var a = ["Clever", "Lucky", "Swift", "Bright", "Happy", "Brave", "Witty", "Sunny", "Quick", "Jolly"];
    var b = ["Fox", "Owl", "Otter", "Panda", "Tiger", "Robin", "Koala", "Falcon", "Puffin", "Lynx"];
    var r = function (l) { return l[Math.floor(Math.random() * l.length)]; };
    var n = 10 + Math.floor(Math.random() * 89);
    return r(a) + r(b) + (n === 69 ? 70 : n);
  }

  // Draws the steps into `box` (an element whose root has JOIN_CSS).
  // o: place (for the funnel), title, why (trusted HTML), email, mode ("signup"/"login"),
  //    bar (start as a one-line button), barText (trusted HTML), name (the guest's current name), onDone(name),
  //    daily (offer the daily puzzle email: joining confirms the address and turns it on; otherwise it's a tick box)
  function joinBox(box, o) {
    var place = o.place || "card", mode = o.mode === "login" ? "login" : "signup", email = o.email || "", sentAt = 0;
    var daily = !!o.daily, wantDaily = daily, subOk = null;
    box.classList.add("join");
    function q(sel) { return box.querySelector(sel); }
    function say(text, kind) { var m = q(".msg"); if (m) { m.textContent = text || ""; m.className = "msg" + (kind ? " " + kind : ""); } }
    function busy(on) { var b = q(".go"); if (b) b.disabled = on; }

    function bar() {
      box.classList.add("bar");
      box.innerHTML = "<button type='button' class='jbar'><span>" + (o.barText || (daily ? "<b>Free:</b> a new puzzle in your inbox every day"
          : "<b>Join free:</b> keep your streak, collect badges and get on the leaderboards")) +
        "</span><i aria-hidden='true'>&rsaquo;</i></button>";
      q(".jbar").onclick = function () { logStep("opened", place); box.classList.remove("bar"); askEmail(); var i = q("input"); if (i) i.focus(); };
    }
    function askEmail(note) {
      var up = mode === "signup";
      box.innerHTML = (up && daily
          ? "<h3>" + esc(o.title || "Get a new puzzle every day") + "</h3><p class='why'>" + (o.why ||
              "One short email a day with today's word ladder and the day's games. Free, and you can unsubscribe in one tap.") + "</p>"
          : up
          ? "<h3>" + esc(o.title || "Join BGameWorld free") + "</h3>" + (o.why ? "<p class='why'>" + o.why + "</p>" : "") +
            (o.compact ? "" : "<ul class='perk'>" + PERKS.map(function (p) { return "<li>" + esc(p) + "</li>"; }).join("") + "</ul>")
          : "<h3>Log in to BGameWorld</h3><p class='why'>We'll email you a 6-digit code. No password needed.</p>") +
        "<form novalidate><label class='sr' for='bgwJoinEmail'>Email</label>" +
        "<input id='bgwJoinEmail' type='email' inputmode='email' autocomplete='email' autocapitalize='off' spellcheck='false' placeholder='Your email' value='" + esc(email) + "'>" +
        "<button class='go' type='submit'>" + (up ? (daily ? "Get the daily puzzle" : o.compact ? "Join free" : "Get my code") : "Email me a code") + "</button></form>" +
        (up && !daily ? "<label class='opt'><input type='checkbox' data-daily" + (wantDaily ? " checked" : "") + "> Also email me a new puzzle every day</label>" : "") +
        "<p class='msg' role='status' aria-live='polite'></p>" +
        "<div class='row'><button type='button' data-switch>" + (up ? "Already a member? Log in" : "New here? Join free") + "</button></div>" +
        (up && daily ? "<p class='fine'>We'll email you a 6-digit code to confirm it's you. No password.</p>"
          : up && !o.compact ? "<p class='fine'>Free, no password. Every game you've played stays with you.</p>" : "");
      if (note) say(note.t, note.k);
      var cb = q("[data-daily]");
      if (cb) cb.onchange = function () { wantDaily = cb.checked; };
      q("form").onsubmit = function (e) { e.preventDefault(); sendCode(q("input").value.trim(), false); };
      q("[data-switch]").onclick = function () { mode = up ? "login" : "signup"; email = q("input").value.trim(); askEmail(); };
    }
    function sendCode(addr, again, note) {
      if (!EMAIL_RE.test(addr)) { say("Enter your email address so we can send you a code.", "err"); var i = q("input"); if (i) i.focus(); return; }
      if (SAMPLE_RE.test(addr)) { say("That's a sample address. Enter your own email so the code can reach you.", "err"); var j = q("input"); if (j) j.focus(); return; }
      email = addr; busy(true); say(again ? "Sending a new code..." : "Sending your code...");
      if (!again) logStep("started", place);
      var req = mode === "login"
        ? authFetch("/auth/v1/otp", "POST", { email: addr, create_user: false })
        : playerToken().then(function (t) { return t ? authFetch("/auth/v1/user", "PUT", { email: addr }, t) : { ok: false, status: 0, j: null }; });
      req.then(function (r) {
        busy(false);
        var m = errText(r), c = errCode(r);
        if (r.ok) {
          sentAt = Date.now();
          logStep(mode === "login" ? "login_sent" : "code_sent", place);
          return askCode(note || (again ? { t: "We sent a new code.", k: "ok" } : null));
        }
        if (mode === "signup" && (c === "email_exists" || /already (been )?registered|already exists/i.test(m))) {
          mode = "login";
          return sendCode(addr, true, { t: "You already have an account, so we sent you a code to log in.", k: "ok" });
        }
        if (mode === "login" && (c === "otp_disabled" || /signups not allowed|not found/i.test(m))) {
          mode = "signup";
          return askEmail({ t: "There's no account with that email yet. Join free here.", k: "err" });
        }
        logStep("send_failed", place);
        say(friendly(r), "err");
      });
    }
    function askCode(note) {
      box.innerHTML = "<h3>Check your email</h3><p class='why'>We sent a code to <b>" + esc(email) + "</b>. It can take a minute, so check spam too.</p>" +
        "<form novalidate><label class='sr' for='bgwJoinCode'>Code from the email</label>" +
        "<input id='bgwJoinCode' class='code' inputmode='numeric' autocomplete='one-time-code' maxlength='10' placeholder='000000'>" +
        "<button class='go' type='submit'>" + (mode === "login" ? "Log in" : "Join") + "</button></form>" +
        "<p class='msg' role='status' aria-live='polite'></p>" +
        "<div class='row'><button type='button' data-again>Send a new code</button><button type='button' data-change>Change email</button></div>" +
        "<p class='fine'>No code in the email? Tap the button in it instead.</p>";
      var inp = q("input");
      setTimeout(function () { try { inp.focus(); } catch (e) { /* hidden */ } }, 40);
      inp.addEventListener("input", function () { var v = inp.value.replace(/\D/g, ""); if (v !== inp.value) inp.value = v; });
      q("form").onsubmit = function (e) { e.preventDefault(); verify(inp.value.replace(/\D/g, "")); };
      q("[data-again]").onclick = function () {
        var wait = 60000 - (Date.now() - sentAt);
        if (wait > 0) return say("You can ask for a new code in " + Math.ceil(wait / 1000) + " seconds.", "err");
        sendCode(email, true);
      };
      q("[data-change]").onclick = function () { askEmail(); };
      if (note) say(note.t, note.k);
    }
    function verify(code) {
      if (code.length < 6) { say("Type the code from the email.", "err"); return; }
      busy(true); say("Checking...");
      authFetch("/auth/v1/verify", "POST", { type: mode === "login" ? "email" : "email_change", email: email, token: code }).then(function (r) {
        busy(false);
        if (r.ok && r.j && r.j.access_token) {
          writeSession(r.j);
          logStep(mode === "login" ? "logged_in" : "joined", place);
          try { window.dispatchEvent(new CustomEvent("bgw:joined", { detail: { mode: mode } })); } catch (e) { /* old browser */ }
          return subscribe().then(function () {
            if (mode === "login") return status().then(function (st) { done(st && st.name); });
            return status().then(function (st) { askName(st && st.name); });
          });
        }
        logStep("code_wrong", place);
        say(r.status === 403 || /expired|invalid/i.test(errText(r))
          ? "That code didn't work. Use the newest email's code, or send a new one."
          : friendly(r), "err");
      });
    }
    // Turns on the daily email if they asked for it. subOk: true (on), false (asked, but it failed), null (not asked).
    function subscribe() {
      if (!wantDaily) return Promise.resolve(null);
      return rpc("bgw_set_daily_email", { p_on: true, p_place: place }).then(function (r) {
        subOk = !!(r && r.on);
        if (subOk) logStep("subscribed", place);
        return subOk;
      });
    }
    var SUB_FAIL = "<p class='msg err'>We couldn't switch on the daily email just now. You can turn it on from your profile.</p>";
    function askName(have) {
      var name = have || o.name || suggestName();
      if (!have) rpc("bgw_set_display_name", { p_display_name: name }); // a name straight away; they can change it here
      box.innerHTML = (subOk
          ? "<h3>You're on the list! &#127881;</h3><p class='why'>Your first puzzle email arrives tomorrow. You're a BGameWorld member now too: this is the name other players see on the leaderboards.</p>"
          : "<h3>You're in! &#127881;</h3><p class='why'>This is the name other players see on the leaderboards. Change it if you like.</p>") +
        (subOk === false ? SUB_FAIL : "") +
        "<form novalidate><label class='sr' for='bgwJoinName'>Leaderboard name</label>" +
        "<input id='bgwJoinName' maxlength='20' autocomplete='nickname' spellcheck='false' value='" + esc(name) + "'>" +
        "<button class='go' type='submit'>Save</button></form><p class='msg' role='status' aria-live='polite'></p>";
      q("form").onsubmit = function (e) {
        e.preventDefault();
        var v = q("input").value.trim();
        if (!NAME_RE.test(v)) return say("Use 2 to 20 letters or numbers (spaces, dots, dashes and underscores are fine).", "err");
        if (v === name && have) { logStep("named", place); return done(v); }
        busy(true);
        authFetch("/rest/v1/rpc/bgw_set_display_name", "POST", { p_display_name: v }, token()).then(function (r) {
          busy(false);
          if (r.ok) { logStep("named", place); return done(v); }
          say(errText(r) || "Couldn't save that name. Try another.", "err");
        });
      };
    }
    function done(name) {
      box.innerHTML = (subOk
          ? "<h3>You're on the list" + (name ? ", " + esc(name) : "") + "!</h3>" +
            "<p class='why'>Your first puzzle email arrives tomorrow. Your profile, badges and leaderboard spot are ready too.</p>"
          : "<h3>Welcome to BGameWorld" + (name ? ", " + esc(name) : "") + "!</h3>" +
            "<p class='why'>Your profile, badges and leaderboard spot are ready, on every BGameWorld game.</p>") +
        (subOk === false ? SUB_FAIL : "") +
        "<a class='go' href='" + SITE + "/me/'>See my profile</a>";
      if (o.onDone) o.onDone(name);
    }

    function untouched() {
      var i = q("#bgwJoinEmail");
      if (box.classList.contains("bar")) return true;
      return !!i && !i.value && document.activeElement !== i && !(box.getRootNode && box.getRootNode().activeElement === i);
    }
    if (o.bar) bar(); else askEmail();
    return {
      // Someone who started joining before: fill in their email, unless they're already typing.
      resume: function (addr) {
        if (!untouched()) return;
        email = addr; o.title = "Finish joining BGameWorld";
        o.why = daily ? "You started signing up with this email. Get a code to finish, and your daily puzzle starts tomorrow."
          : "You started signing up with this email. Get a code and you're in.";
        askEmail();
      },
      // A better reason once we know more about the guest (their rank, a return visit).
      retitle: function (title, why) {
        if (!untouched() || mode !== "signup" || daily) return;
        o.title = title; o.why = why;
        if (!box.classList.contains("bar")) askEmail();
      },
    };
  }

  // For pages (bgameworld.com, /me/): the same form in a shadow root inside `el`.
  function mountJoin(el, o) {
    if (!el) return null;
    var root = el.shadowRoot || (el.attachShadow ? el.attachShadow({ mode: "open" }) : el);
    root.innerHTML = "<style>:host{display:block}*{box-sizing:border-box}div{font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#15171a}" + JOIN_CSS + "</style><div></div>";
    o = o || {};
    if (o.daily) o.smart = false;
    if (!registered()) whenSeen(el, function () { logStep("asked", o.place); });
    var box = joinBox(root.querySelector("div"), o);
    if (!o.email) {
      // Wait a moment so the game they just finished is counted, then pick the best reason to join.
      setTimeout(function () {
        Promise.all([status(), o.smart ? rpc("bgw_leaderboards") : Promise.resolve(null)]).then(function (res) {
          var st = res[0], lb = res[1];
          if (st && st.guest && st.pending_email) return box.resume(st.pending_email);
          if (!o.smart || !st || !st.guest) return;
          var rank = lb && lb.me && lb.me.rank, past = st.past_days || 0;
          if (rank && rank <= 20) box.retitle("You'd be #" + rank + " on this week's leaderboard",
            "Join free with just your email to put your name up there and start a streak. No password.");
          else if (past >= 1) box.retitle("Welcome back! Day " + (past + 1),
            "Join free to keep your streak going and collect badges. Just your email, no password.");
        });
      }, o.smart ? 1500 : 0);
    }
    return box;
  }
  // Runs fn once, when at least half of el has been on screen for a second (or straight away without IntersectionObserver).
  function whenSeen(el, fn) {
    if (!window.IntersectionObserver) return fn();
    var timer = null, done = false;
    var io = new IntersectionObserver(function (es) {
      var on = es.some(function (e) { return e.isIntersecting && e.intersectionRatio >= 0.5; });
      if (on && !timer && !done) timer = setTimeout(function () { done = true; io.disconnect(); fn(); }, 1000);
      if (!on && timer) { clearTimeout(timer); timer = null; }
    }, { threshold: [0, 0.5, 1] });
    io.observe(el);
  }

  // ---------- 2. play next ----------
  var BOOST = { timeguess: 1.6, slider: 0.8, jigsaw: 0.5 };
  function pick(st) {
    var seven = (st && st.seven) || [], today = (st && st.today) || [], fav = (st && st.favs) || [];
    var cand = GAMES.filter(function (g) { return !current || g.art !== current.art; });
    function score(g) {
      var s = Math.random();
      if (today.indexOf(g.art) < 0) s += 2;          // not played today
      if (seven.indexOf(g.art) >= 0) s += 1.5;       // in today's Daily Challenge
      if (fav.indexOf(g.art) >= 0) s += 1.2;         // a favourite
      if (BOOST[g.art]) s += BOOST[g.art];           // games we're giving a push (When & Where, the new ones)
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
    var req = s && s.refresh_token
      ? authFetch("/auth/v1/token?grant_type=refresh_token", "POST", { refresh_token: s.refresh_token })
      : authFetch("/auth/v1/signup", "POST", {});
    return req.then(function (r) {
      var j = r.ok ? r.j : null;
      if (!j || !j.access_token) { try { localStorage.removeItem("bgw-wnw-guest"); } catch (e) {} return null; }
      store("bgw-wnw-guest", JSON.stringify({
        access_token: j.access_token, refresh_token: j.refresh_token,
        expires_at: j.expires_at || Math.floor(Date.now() / 1000) + (j.expires_in || 3600),
      }));
      return j.access_token;
    });
  }
  function logFinish(e) {
    var game = e && e.detail && e.detail.game;
    if (!game) return;
    function send(t) { authFetch("/rest/v1/rpc/log_finish", "POST", { p_game: game, p_site: SITE_NAME }, t, true); }
    var t = token();
    if (!t && game === "timeguess") wnwToken().then(send); else send(t);
  }
  window.addEventListener("bgw:finished", logFinish);



  // ---------- the leaderboards' top 3, on the finish card for everyone ----------
  function topBlock(lb, guest) {
    if (!lb) return "";
    var week = (lb.week || []).slice(0, 3), days = (lb.play_streaks || []).slice(0, 3);
    if (!week.length && !days.length) return "";
    var medal = ["&#129351;", "&#129352;", "&#129353;"];
    function list(rows, val) {
      if (!rows.length) return "<li class='none'>Be the first!</li>";
      return rows.map(function (r, i) {
        return "<li" + (r.you ? " class='you'" : "") + "><span class='m' aria-hidden='true'>" + medal[i] + "</span><span class='n'>" + esc(r.name || "Player") + "</span><span class='v'>" + val(r) + "</span></li>";
      }).join("");
    }
    var me = lb.me || {}, line = "";
    if (guest) line = me.rank ? "You'd be <b>#" + me.rank + "</b> this week. Join free to get your name up here." : "Join free to get your name on the leaderboards.";
    else if (me.rank) line = "You're <b>#" + me.rank + "</b> this week" + (me.play_streak ? " &middot; &#128293; " + me.play_streak + "-day streak" : "") + ".";
    else if (me.play_streak) line = "&#128293; You're on a " + me.play_streak + "-day streak.";
    return "<div class='top3'><div class='th'><b>Leaderboards</b><a href='" + SITE + "/me/#boards'>See all</a></div>" +
      "<div class='cols'><div><h3>This week</h3><ol>" + list(week, function (r) { return r.score; }) + "</ol></div>" +
      "<div><h3>Day streaks</h3><ol>" + list(days, function (r) { return "&#128293;" + r.streak; }) + "</ol></div></div>" +
      (line ? "<p class='me'>" + line + "</p>" : "") + "</div>";
  }
  var TOP_CSS = ".top3{margin-top:10px;text-align:left;border-radius:12px;padding:12px 14px;background:#FBF3E4;border:1px solid #EAD9B8;color:#2B2116}" +
    ".top3 .th{display:flex;align-items:baseline;justify-content:space-between}.top3 .th b{font:700 17px 'Zilla Slab',Rockwell,Georgia,serif;color:#1d150c}.top3 .th a{font-size:13px;font-weight:700;color:#17694A;text-decoration:none}" +
    ".top3 .cols{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:6px}" +
    ".top3 h3{margin:0 0 4px;font-size:12.5px;font-weight:700;color:#17694A}" +
    ".top3 ol{list-style:none;margin:0;padding:0;display:grid;gap:3px}.top3 li{display:flex;align-items:center;gap:6px;font-size:13.5px;min-width:0}" +
    ".top3 .m{flex:none}.top3 .n{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.top3 .v{flex:none;font-weight:800}" +
    ".top3 li.you .n{font-weight:800;color:#17694A}.top3 li.none{color:#6a5a45}" +
    ".top3 .me{margin:8px 0 0;font-size:13px;color:#5d4f3d}";

  // ---------- on the finish card: the new games and the shop ----------
  var NEW_GAMES = ["slider", "jigsaw"]; // newest first
  function promoBlock() {
    var fresh = GAMES.filter(function (g) { return NEW_GAMES.indexOf(g.art) >= 0 && (!current || g.art !== current.art); })[0];
    return fresh ? "<a class='promo newg' href='" + fresh.url + "?ref=finish-new'><img src='" + SITE + "/art/" + fresh.guide + "-poster.webp' alt=''>" +
        "<span><i>New game</i><b>" + esc(fresh.name) + "</b><small>" + esc(fresh.line) + "</small></span><span class='arr' aria-hidden='true'>&rarr;</span></a>" : "";
  }
  function shopPromo() {
    return "<a class='promo shop' href='" + SITE + "/shop/?ref=finish'><img src='" + SITE + "/shop/img/pr-ocean-activity-pack-for-kids.jpg' alt=''>" +
        "<span><i>Puzzle packs to print</i><b>Word searches, mazes and more</b><small>Print at home or solve on your phone &middot; from $3.99</small></span><span class='arr' aria-hidden='true'>&rarr;</span></a>";
  }
  // The Wordezy Ladder Pass ($4.99 once): a blue ticket on every finish card for players without it.
  function passPromo(spot) {
    var tiles = function (w, on) { return "<span class='pt" + (on ? " on" : "") + "'>" + w.split("").map(function (c) { return "<u>" + c + "</u>"; }).join("") + "</span>"; };
    return "<a class='passad' href='" + SITE + "/pass/?utm_source=site&amp;utm_medium=promo&amp;utm_campaign=ladder-pass&amp;utm_content=" + spot + "'>" +
      "<span class='pl' aria-hidden='true'>" + tiles("warm", 1) + tiles("ward", 1) + tiles("word", 1) + tiles("cold") + "</span>" +
      "<span class='pc'><i>Wordezy Ladder Pass</i><b>Unlimited word ladders</b><small>Nearly 600 ladders at three levels. $4.99 once, no subscription.</small>" +
      "<span class='pb'>Get the Pass &middot; $4.99</span></span></a>";
  }
  var PASS_CSS = "a.passad{display:flex;align-items:stretch;gap:14px;margin:10px 0 4px;padding:14px;border-radius:14px;background:#9CC3F0;color:#121212;text-decoration:none;text-align:left;border:2px solid #121212;box-shadow:0 4px 0 #121212;transition:transform .15s}" +
    "a.passad:hover,a.passad:focus-visible{transform:translateY(-2px);outline:none}" +
    "a.passad .pl{flex:none;align-self:center;display:flex;flex-direction:column;gap:3px;padding:0 6px;border-left:3px solid #121212;border-right:3px solid #121212}" +
    "a.passad .pt{display:flex;gap:3px}a.passad .pt u{display:grid;place-items:center;width:17px;height:17px;border-radius:3px;background:#fff;box-shadow:inset 0 0 0 1.5px #121212;font:700 11px/1 'Zilla Slab',Rockwell,Georgia,serif;text-decoration:none;text-transform:uppercase}" +
    "a.passad .pt.on u{background:#121212;color:#fff}" +
    "a.passad .pc{display:flex;flex-direction:column;min-width:0}" +
    "a.passad i{font-style:normal;font-size:12.5px;font-weight:700}" +
    "a.passad b{font:700 19px/1.15 'Zilla Slab',Rockwell,Georgia,serif}a.passad small{margin-top:2px;font-size:13px;line-height:1.35}" +
    "a.passad .pb{align-self:flex-start;margin-top:8px;padding:8px 16px;border-radius:999px;background:#121212;color:#fff;font-weight:700;font-size:14px}" +
    "@media (max-width:360px){a.passad .pl{display:none}}";
  // Promo style: cream paper, deep green (#17694A), slab names, no gradients.
  var PROMO_CSS = "a.promo{display:flex;align-items:center;gap:12px;margin-top:10px;text-align:left;text-decoration:none;color:#2B2116;border-radius:12px;padding:10px 12px;background:#FBF3E4;border:1px solid #EAD9B8;transition:transform .15s}" +
    "a.promo:hover,a.promo:focus-visible{transform:translateY(-2px);outline:none;border-color:#17694A}" +
    "a.promo img{width:46px;height:46px;border-radius:6px;object-fit:cover;flex:none;background:#24123a}" +
    "a.promo i{display:block;font-style:normal;font-size:12.5px;font-weight:700;color:#17694A}" +
    "a.promo b{display:block;font:700 16px/1.25 'Zilla Slab',Rockwell,Georgia,serif;color:#1d150c}a.promo small{display:block;font-size:13px;color:#6a5a45}a.promo .arr{margin-left:auto;font-size:20px;color:#17694A}" +
    "a.promo.newg{border-left:5px solid #17694A}";

  // A message from the notification bell, on the finish card (games have no bell of their own).
  function msgBlock(m, more) {
    var href = bellLink(m);
    return "<div class='msg'><span class='bi' aria-hidden='true'>" + BELL_SVG + "</span><div><i>" + (m.personal ? "A message for you" : "Message from BGameWorld") + "</i><b>" + esc(m.title) + "</b>" +
      (m.body ? "<p>" + esc(m.body) + "</p>" : "") + (href ? "<a class='msgbtn' href='" + esc(href) + "'>" + esc(m.link_label || "Open") + "</a>" : "") +
      (more > 0 ? "<a class='more' href='" + SITE + "/?bell=1'>" + more + " more message" + (more > 1 ? "s" : "") + " &rarr;</a>" : "") + "</div></div>";
  }
  var MSG_CSS = ".msg{display:flex;gap:12px;margin:0 0 12px;padding:12px 14px;border-radius:14px;background:#F4EEFC;border:1.5px solid #DCCBF5;text-align:left;color:#1d1a22}" +
    ".msg .bi{flex:none;display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:#7C3AED;color:#fff}.msg .bi svg{width:19px;height:19px}" +
    ".msg i{display:block;font-style:normal;font-size:12.5px;font-weight:700;color:#7C3AED}.msg b{display:block;font-size:16px;font-weight:800;margin-top:1px}" +
    ".msg p{margin:2px 0 0;font-size:14px;color:#4a4352;white-space:pre-line}" +
    ".msg a.msgbtn{display:inline-block;margin-top:8px;padding:7px 15px;border-radius:999px;background:#121212;color:#fff;font-weight:800;font-size:13.5px;text-decoration:none}" +
    ".msg a.more{display:block;margin-top:6px;font-size:13px;font-weight:700;color:#7C3AED;text-decoration:none}" +
    "@media (prefers-color-scheme:dark){.msg{background:#241a38;border-color:#3d2d5e;color:#f5f0fc}.msg p{color:#cdc1e2}.msg i,.msg a.more{color:#C4A5FA}.msg a.msgbtn{background:#f5f0fc;color:#121212}}";

  var lastFinish = 0;
  var MINUTES = { wordezy: 3, wordsearch: 5, scramble: 3, ladder: 2, warmezy: 4, letterezy: 4, lingoezy: 2, sortezy: 3, linkezy: 2, mergezy: 5, timeguess: 3, jigsaw: 6, slider: 4 };
  var NEXT_CSS =
    ".mystats{margin:14px 0 4px}.mystats .nums{display:flex;justify-content:space-around;text-align:center}.mystats .nums b{display:block;font-size:24px;font-weight:800;color:#2c3340}.mystats .nums small{font-size:12px;color:#6a6f7a}" +
    ".mystats .histlink{display:block;margin-top:8px;font-size:14px;font-weight:700;color:#2f7d4f;text-decoration:none}" +
    ".mystats .hist{position:relative;display:block;width:100%;margin-top:10px;padding:0;border:1.5px solid #e6e1d8;border-radius:16px;background:#fff;overflow:hidden;cursor:pointer;font:inherit;color:inherit}" +
    ".mystats .fake{position:absolute;inset:0;display:flex;align-items:flex-end;justify-content:center;gap:10px;padding:10px;filter:blur(3px)}.mystats .fake i{display:block;width:18px;border-radius:4px;background:#8fcfa5}" +
    ".mystats .lock{position:relative;display:flex;flex-direction:column;justify-content:center;min-height:60px;padding:10px 12px;background:rgba(255,255,255,.7)}.mystats .lock b{font-size:15px;color:#2c3340}.mystats .lock small{font-size:12.5px;color:#55606e;margin-top:2px}" +
    ".done{display:flex;align-items:center;gap:14px;margin:2px 0 16px;text-align:left}.done .em{font-size:40px;line-height:1}.done h2{margin:0;font-size:22px}.done p{margin:2px 0 0;font-size:14px}" +
    "a.next{display:flex;align-items:center;gap:14px;text-align:left;text-decoration:none;color:#2c3340;background:#fffaeb;border:1.5px solid #fbe7a8;border-radius:22px;padding:14px 16px;transition:transform .15s,box-shadow .15s}" +
    "a.next:hover,a.next:focus-visible{transform:translateY(-2px);box-shadow:0 10px 24px -12px rgba(180,130,0,.6);outline:none}" +
    "a.next img{width:58px;height:58px;border-radius:14px;object-fit:cover;flex:none;background:#24123a}" +
    "a.next b{display:block;font-size:19px;font-weight:800}a.next small{display:block;font-size:14px;color:#6a6f7a;margin-top:2px}a.next .arr{margin-left:auto;font-size:22px;color:#2c3340}" +
    ".acts{display:flex;justify-content:center;gap:14px;margin:18px 0 16px}" +
    ".mailme{display:flex;align-items:center;gap:12px;width:100%;text-align:left;font:inherit;background:#eef5ff;border:1.5px solid #cddff8;border-radius:16px;padding:12px 14px;margin:12px 0 0;cursor:pointer;color:#1d2a40}" +
    ".mailme .em{font-size:24px;line-height:1}.mailme b{display:block;font-size:14.5px}.mailme small{display:block;font-size:12.5px;color:#5b6170}" +
    ".mailme i{font-style:normal;margin-left:auto;font-weight:800;font-size:14px;color:#1d4ed8;white-space:nowrap}.mailme:disabled{cursor:default}" +
    "@media (prefers-color-scheme:dark){.mailme{background:#16233a;border-color:#2c4266;color:#eef3fb}.mailme small{color:#a9b3c8}.mailme i{color:#93c5fd}}" +
    ".act{display:flex;flex-direction:column;align-items:center;gap:6px;background:none;border:0;padding:0;font:inherit;font-size:12.5px;color:#4a5262;text-decoration:none;cursor:pointer}" +
    ".act i{display:grid;place-items:center;width:52px;height:52px;border-radius:50%;background:#f1f2f4;font-style:normal;transition:background .15s}.act:hover i{background:#e5e7eb}.act svg{width:22px;height:22px;fill:#2c3340}" +
    ".act.on i{background:#fff1c2}.act.on svg{fill:#d97706}" +
    ".prog{display:flex;align-items:center;gap:14px;text-align:left;background:#f0f4fa;border:1.5px solid #d5e0f0;border-radius:20px;padding:12px 14px;text-decoration:none;color:#2c3340}" +
    ".prog img{width:52px;height:52px;border-radius:50%;flex:none;background:#14183a}.prog .t{flex:1;display:block}.prog .bar,.prog small{display:block}.prog b{display:block;font-size:15.5px;font-weight:800}" +
    ".prog .bar{height:8px;border-radius:99px;background:#dfe3ea;margin:7px 0 5px;overflow:hidden}.prog .bar u{display:block;height:100%;border-radius:inherit;background:#1d64c8;text-decoration:none}" +
    ".prog small{font-size:13px;color:#5b6170}" +
    ".also{margin:12px 0 0;font-size:13px;color:#6a6f7a}.also a{color:#2c3340;font-weight:700}" +
    "@media (prefers-color-scheme:dark){a.next{background:#2b2414;border-color:#5a4a1c;color:#f5f0fc}a.next small{color:#cbbf9f}a.next .arr{color:#f5f0fc}" +
    ".act{color:#cdc1e2}.act i{background:#2c2240}.act:hover i{background:#3a2d55}.act svg{fill:#f5f0fc}.act.on i{background:#4a3a12}.act.on svg{fill:#fbbf24}" +
    ".prog{background:#1b2236;border-color:#2c3a5c;color:#f5f0fc}.prog .bar{background:#2c3550}.prog small,.also{color:#a9b3c8}.also a{color:#f5f0fc}}";
  var ICON = {
    share: "<svg viewBox='0 0 24 24'><path d='M18 16.1c-.8 0-1.5.3-2 .8l-7.1-4.2c.1-.2.1-.5.1-.7s0-.5-.1-.7L16 7.2c.5.5 1.2.8 2 .8 1.7 0 3-1.3 3-3s-1.3-3-3-3-3 1.3-3 3c0 .2 0 .5.1.7L8 9.8C7.5 9.3 6.8 9 6 9c-1.7 0-3 1.3-3 3s1.3 3 3 3c.8 0 1.5-.3 2-.8l7.1 4.2c-.1.2-.1.4-.1.6 0 1.6 1.3 2.9 2.9 2.9s2.9-1.3 2.9-2.9-1.2-2.9-2.8-2.9z'/></svg>",
    trophy: "<svg viewBox='0 0 24 24'><path d='M19 5h-2V3H7v2H5c-1.1 0-2 .9-2 2v1c0 2.6 1.9 4.7 4.4 5 .6 1.5 2 2.7 3.6 3v3H8v2h8v-2h-3v-3c1.6-.3 3-1.5 3.6-3 2.5-.3 4.4-2.4 4.4-5V7c0-1.1-.9-2-2-2zM5 8V7h2v3.8C5.8 10.4 5 9.3 5 8zm14 0c0 1.3-.8 2.4-2 2.8V7h2v1z'/></svg>",
    seven: "<svg viewBox='0 0 24 24'><path d='M19 4h-1V2h-2v2H8V2H6v2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 16H5V10h14v10zm0-12H5V6h14v2z'/></svg>",
    home: "<svg viewBox='0 0 24 24'><path d='M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z'/></svg>",
    star: "<svg viewBox='0 0 24 24'><path d='M12 17.3l6.2 3.7-1.6-7 5.4-4.7-7.1-.6L12 2 9.1 8.7 2 9.3l5.4 4.7-1.6 7z'/></svg>",
    me: "<svg viewBox='0 0 24 24'><path d='M12 12c2.7 0 4.8-2.1 4.8-4.8S14.7 2.4 12 2.4 7.2 4.5 7.2 7.2 9.3 12 12 12zm0 2.4c-3.2 0-9.6 1.6-9.6 4.8v2.4h19.2v-2.4c0-3.2-6.4-4.8-9.6-4.8z'/></svg>",
  };

  // The guest's sign-up box on the finish card: open with a reason after their first
  // game ever and on the first game of a return day (with a lost-progress warning),
  // otherwise a one-line button.
  function joinPitch(st, lb, today) {
    var past = (st && st.past_days) || 0, pending = st && st.pending_email;
    var rank = lb && lb.me && lb.me.rank, rankLine = rank && rank <= 10 ? " You'd be <b>#" + rank + "</b> on this week's leaderboard." : "";
    var firstToday = today.length <= 1;
    if (pending) return { open: true, place: "finish_pending", email: pending, title: "Finish joining BGameWorld",
      why: "You started signing up. We'll email you a code to finish." + rankLine };
    if (past === 0 && firstToday) return { open: true, place: "finish_first", daily: true, title: "Get a new puzzle every day",
      why: "Liked that? Get one short email a day with today's word ladder and the day's games. Free, and you can unsubscribe in one tap." };
    // Loss aversion: once a guest has played on 2+ days, say plainly that all of it lives
    // only in this browser. Shown on the first finish of the day, and once more that day
    // on a later finish if the first one was skipped.
    var dayKey = new Date().toISOString().slice(0, 10), lossSeen = store("bgw_loss_seen") === dayKey;
    if (past >= 1 && (firstToday || !lossSeen)) {
      store("bgw_loss_seen", dayKey);
      return { open: true, place: firstToday ? "finish_return" : "finish_loss",
        title: "Your " + (past + 1) + " days of play live only on this device",
        why: "As a guest, your streak, stats and badges are saved in this browser only. Clear it or switch phones and they're gone. Join free in 30 seconds to keep them on every device." + rankLine };
    }
    return { open: false, place: "finish_more", daily: true, barText: "<b>Free:</b> a new puzzle in your inbox every day" };
  }

  // Every game's finish card shows the player's numbers. Guests see them too, but the
  // history behind them (per game, day by day) is for members: it's the reason to join.
  function statsBlock(p, guest) {
    if (!p || !p.plays) return "";
    var n = function (v, l) { return "<span><b>" + (v || 0) + "</b><small>" + l + "</small></span>"; };
    var nums = "<div class='nums'>" + n(p.streak, "Day streak") + n(p.plays, "Puzzles solved") + n(p.days, "Days played") + "</div>";
    if (!guest) return "<div class='mystats'>" + nums + "<a class='histlink' href='" + SITE + "/me/'>See your full stats history &rarr;</a></div>";
    var bars = [3, 6, 4, 8, 5, 7, 9].map(function (h) { return "<i style='height:" + h * 4 + "px'></i>"; }).join("");
    return "<div class='mystats'>" + nums +
      "<button type='button' class='hist' data-statlock><span class='fake' aria-hidden='true'>" + bars + "</span>" +
      "<span class='lock'><b>&#128274; See your stats history</b><small>Every game and day you've played. Free for members.</small></span></button></div>";
  }

  function playNext(e) {
    // A game can show its own next step (Word Ladder offers today's ladder after a puzzle from a Pin).
    if (e && e.detail && e.detail.quiet) return;
    if (Date.now() - lastFinish < 10000) return; // one card per finish
    lastFinish = Date.now();
    var guest = !registered();
    Promise.all([status(), boards(), guest ? Promise.resolve(null) : rpc("bgw_daily_email_status"), rpc("bgw_profile"),
        playerToken().then(function (t) { return t ? rpc("ladder_pass_status", {}, t) : null; }).catch(function () { return null; }),
        playerToken().then(function (t) { return t ? rpc("bell_inbox", {}, t) : null; }).catch(function () { return null; })]).then(function (res) {
      var st = res[0], lb = res[1], mail = res[2], prof = res[3], pass = res[4], inbox = res[5];
      // The newest message they haven't read yet (from the notification bell) goes near the top of the card.
      var msg = inbox && inbox.items ? inbox.items.filter(function (m) { return !m.read; })[0] : null;
      var moreMsgs = msg ? inbox.unread - 1 : 0;
      // The Pass ad: for everyone without a pass (left out if the check failed, so buyers are never pestered).
      var isLadder = !!(current && current.art === "ladder");
      var showPass = !!(pass && !pass.has_pass);
      // Members who haven't got the daily email: one tap to turn it on, offered at most once a day.
      var day = new Date().toISOString().slice(0, 10);
      var offerMail = !!(mail && mail.email && !mail.on && store("bgw-mailask") !== day);
      if (offerMail) store("bgw-mailask", day);
      setTimeout(function () {
        if (document.querySelector('[role="dialog"][aria-modal="true"]') && !host) return; // the game's own dialog is up
        var seven = (st && st.seven) || sevenToday(), today = (st && st.today) || [], fav = (st && st.favs) || [];
        if (current && today.indexOf(current.art) < 0) today = today.concat(current.art); // the game they just finished
        var picks = pick({ seven: seven, today: today, favs: fav }), next = picks[0];
        var doneSeven = seven.filter(function (a) { return today.indexOf(a) >= 0; }).length;
        var inSeven = next && seven.indexOf(next.art) >= 0 && today.indexOf(next.art) < 0;
        var shareUrl = (current ? current.url : SITE + "/") + "?ref=share";
        var pitch = guest ? joinPitch(st, lb, today) : null, joined = false;
        var isFav = current && fav.indexOf(current.art) >= 0;
        open(
          "<div class='done'><span class='em' aria-hidden='true'>&#127881;</span><div><h2>Nice one!</h2><p>" +
            (current ? "Today's " + esc(current.name) + " is done." : "Puzzle done.") + " Keep going?</p></div></div>" +
          (msg ? msgBlock(msg, moreMsgs) : "") +
          (showPass && isLadder ? passPromo("finish-ladder") : "") +
          (next ? "<a class='next' href='" + next.url + "'><img src='" + SITE + "/art/" + next.guide + "-poster.webp' alt=''>" +
            "<span><b>Play " + esc(next.name) + "</b><small>" + (MINUTES[next.art] || 3) + " min" + (inSeven ? " &middot; Daily Challenge" : "") + "</small></span><span class='arr' aria-hidden='true'>&rarr;</span></a>" : "") +
          (showPass && !isLadder ? passPromo("finish-" + (current ? current.art : "game")) : "") +
          topBlock(lb, guest) +
          (showPass ? "" : shopPromo()) +
          statsBlock(prof, guest) +
          (guest ? "<div data-join></div>" : "") +
          (offerMail ? "<button type='button' class='mailme' data-mailme><span class='em' aria-hidden='true'>&#128236;</span>" +
            "<span><b>Get a new puzzle by email every day</b><small>One short email. Unsubscribe in one tap.</small></span><i>Turn on</i></button>" : "") +
          "<div class='acts'>" +
            "<button type='button' class='act' data-share><i>" + ICON.share + "</i>Share</button>" +
            (guest || !current ? "" : "<button type='button' class='act" + (isFav ? " on" : "") + "' data-fav aria-pressed='" + !!isFav + "' title='Show " + esc(current.name) + " first in your menu'><i>" + ICON.star + "</i>Favourite</button>") +
            "<button type='button' class='act' data-board><i>" + ICON.trophy + "</i>Leaderboard</button>" +
            (guest ? "<a class='act' href='" + SITE + "/#challenge'><i>" + ICON.seven + "</i>Daily Challenge</a><a class='act' href='" + SITE + "/'><i>" + ICON.home + "</i>Home</a>"
                   : "<a class='act' href='" + SITE + "/me/'><i>" + ICON.me + "</i>Profile</a>") +
          "</div>" +
          (guest ? "" : "<a class='prog' href='" + SITE + "/#challenge'><img src='" + SITE + "/icon.webp' alt=''>" +
            "<span class='t'><b>" + (doneSeven >= seven.length ? "Daily Challenge complete!" : "Today's Daily Challenge") + "</b>" +
            "<span class='bar'><u style='width:" + Math.round(doneSeven / (seven.length || 3) * 100) + "%'></u></span>" +
            "<small>" + doneSeven + " / " + (seven.length || 3) + " games played</small></span></a>") +
          promoBlock() +
          (picks.length > 1 ? "<p class='also'>Or try " + picks.slice(1).map(function (g) { return "<a href='" + g.url + "'>" + esc(g.name) + "</a>"; }).join(" or ") + "</p>" : ""),
          { label: "Play next", onClose: function () { if (pitch && pitch.open && !joined) logStep("dismissed", pitch.place); } },
          function (r, dismiss) {
            r.querySelector(".card").insertAdjacentHTML("afterbegin", "<style>" + NEXT_CSS + PROMO_CSS + PASS_CSS + TOP_CSS + MSG_CSS + "</style>");
            if (msg) {
              rpc("bell_open", { p_ids: [msg.id] });
              var mg = r.querySelector("a.msgbtn");
              if (mg) mg.onclick = function () { var t = token(); if (t) authFetch("/rest/v1/rpc/bell_click", "POST", { p_id: msg.id }, t, true); };
            }
            var jb = r.querySelector("[data-join]");
            if (jb && pitch) {
              logStep("asked", pitch.place);
              joinBox(jb, { place: pitch.place, bar: !pitch.open, barText: pitch.barText, title: pitch.title, why: pitch.why, daily: pitch.daily,
                email: pitch.email, name: st && st.name, onDone: function () { joined = true; } });
            }
            var lk = r.querySelector("[data-statlock]");
            if (lk) lk.onclick = function () {
              logStep("opened", "finish_stats");
              var j = r.querySelector("[data-join]");
              if (!j) { location.href = joinUrl(); return; }
              j.scrollIntoView({ behavior: "smooth", block: "center" });
              var b = j.querySelector("input, button"); if (b && b.tagName === "BUTTON" && !j.querySelector("input")) b.click();
              setTimeout(function () { var i = j.querySelector("input"); if (i) i.focus(); }, 350);
            };
            var mb = r.querySelector("[data-mailme]");
            if (mb) mb.onclick = function () {
              mb.disabled = true; mb.querySelector("i").textContent = "...";
              rpc("bgw_set_daily_email", { p_on: true, p_place: "finish_member" }).then(function (x) {
                if (x && x.on) {
                  logStep("subscribed", "finish_member");
                  mb.innerHTML = "<span class='em' aria-hidden='true'>&#9989;</span><span><b>You're on the list!</b><small>Your first puzzle email arrives tomorrow.</small></span>";
                } else { mb.disabled = false; mb.querySelector("i").textContent = "Try again"; }
              });
            };
            r.querySelector("[data-board]").onclick = function () {
              var el = document.getElementById("leaderboard");
              if (el) { dismiss(); el.scrollIntoView({ behavior: "smooth", block: "start" }); } else location.href = SITE + "/me/#boards";
            };
            var fb = r.querySelector("[data-fav]");
            if (fb) fb.onclick = function () {
              var on = fb.getAttribute("aria-pressed") !== "true";
              fb.classList.toggle("on", on); fb.setAttribute("aria-pressed", String(on));
              rpc("bgw_set_favourite", { p_art: current.art, p_on: on }).then(function (list) { if (list && lastStatus) lastStatus.favs = list; });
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
    ".badge.done{background:rgba(255,255,255,.9);color:#1e7d4a}.badge.fav{background:#fff;color:#b45309}" +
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
      var seven = (st && st.seven) || sevenToday(), today = (st && st.today) || [], fav = (st && st.favs) || [], member = registered();
      var list = GAMES.filter(function (g) { return g.art !== here; }).map(function (g) {
        var played = today.indexOf(g.art) >= 0, inSeven = seven.indexOf(g.art) >= 0, isFav = fav.indexOf(g.art) >= 0;
        return { g: g, played: played, inSeven: inSeven, fav: isFav, rank: (played ? 0 : 4) + (inSeven ? 2 : 0) + (isFav ? 2.5 : 0) + (BOOST[g.art] || 0) + Math.random() };
      }).sort(function (a, b) { return b.rank - a.rank; }).slice(0, 6);
      var left = seven.filter(function (a) { return today.indexOf(a) < 0; }).length;
      var strip = member
        ? (left ? "<a class='seven' href='" + SITE + "/#challenge'><b>&#128293;</b><span>Daily Challenge: " + (seven.length - left) + " of " + seven.length + " done. Finish all three to grow your streak.</span>&rsaquo;</a>"
                : "<a class='seven' href='" + SITE + "/#challenge'><b>&#127942;</b><span>Daily Challenge complete! See today's leaderboard.</span>&rsaquo;</a>")
        : "<a class='seven' href='" + SITE + "/me/'><b>&#10022;</b><span>Join free: your own profile, badges and a spot on the leaderboards.</span>&rsaquo;</a>";
      root.innerHTML = "<style>" + MORE_CSS + "</style><section class='panel' aria-label='More free games'>" +
        "<span class='kick'><i>&#10022;</i> More free puzzles today</span>" +
        "<h3>Play your next game</h3><p class='sub'>New puzzles every day. Free, no download.</p>" + strip +
        "<div class='grid'>" + list.map(function (x) {
          var badge = x.played ? "<span class='badge done'>&#10003; Played</span>" : x.fav ? "<span class='badge fav'>&#9733; Favourite</span>" : x.inSeven ? "<span class='badge'>Daily Challenge</span>" : "";
          return "<a class='card" + (x.played ? " played" : "") + "' href='" + x.g.url + "'>" +
            "<span class='pic'><img src='" + SITE + "/art/" + x.g.guide + "-poster.webp' alt='' loading='lazy'>" + badge + "</span>" +
            "<span class='body'><span class='name'>" + esc(x.g.name) + "</span><span class='hook'>" + esc(HOOK[x.g.art] || x.g.line) + "</span>" +
            "<span class='go'>" + (x.played ? "Play again" : "Play now") + " &#9656;</span></span></a>";
        }).join("") + "</div>" +
        "<a class='all' href='" + SITE + "/'>See all " + GAMES.length + " games on BGameWorld &rarr;</a></section>";
    }
    draw(lastStatus);           // straight away, then again with what they've played today
    status().then(function (st) { if (st) draw(st); });
    window.addEventListener("bgw:finished", function () { setTimeout(function () { status().then(function (st) { if (st) draw(st); }); }, 1500); });
  }
  function findMore() {
    var els = document.querySelectorAll("[data-bgw-more-games]:not([data-bgw-done])");
    for (var i = 0; i < els.length; i++) renderMore(els[i]);
    findJoin();
  }
  // A game can place the join form itself, e.g. on its own end screen:
  // <div data-bgw-join data-place="ladder_link" data-offer="daily" data-title="..." data-why="..."></div>. Guests only.
  // data-offer="daily" offers the daily puzzle email (the Pin ladder's end screen always does).
  function findJoin() {
    var els = document.querySelectorAll("[data-bgw-join]:not([data-bgw-done])");
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      el.setAttribute("data-bgw-done", "1");
      if (registered()) { el.hidden = true; continue; }
      var pl = el.getAttribute("data-place") || "inline", dly = el.getAttribute("data-offer") === "daily" || pl === "ladder_link";
      mountJoin(el, { place: pl, daily: dly,
        title: el.getAttribute("data-title") || (dly ? null : "Nice solve! Start a streak"),
        why: el.getAttribute("data-why") ? esc(el.getAttribute("data-why")) : dly ? null
          : "Join free with just your email: your wins count toward a streak, badges and the leaderboard. No password.",
        bar: el.getAttribute("data-bar") === "1", compact: el.getAttribute("data-compact") !== "0", smart: el.getAttribute("data-smart") !== "0" });
    }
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
    ".login{color:#2c3340;font-size:15px;font-weight:700;text-decoration:underline;text-underline-offset:3px;margin-right:auto}" +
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
    "a.it small{margin-left:auto;font-size:11px;font-weight:800;color:#6d28d9;background:#f1e8ff;border-radius:999px;padding:3px 8px}" +
    ".foot{padding:16px 24px 4px;font-size:13px;color:#8a909c}.foot a{color:#8a909c}" +
    "@media (prefers-reduced-motion:reduce){.panel,.back{transition:none}}";
  var MI = {
    user: "<svg viewBox='0 0 24 24'><path d='M15 19c0-2.2-2.7-4-6-4s-6 1.8-6 4'/><circle cx='9' cy='8' r='4'/><path d='M19 8v6M16 11h6'/></svg>",
    me: "<svg viewBox='0 0 24 24'><path d='M12 12c2.7 0 4.8-2.1 4.8-4.8S14.7 2.4 12 2.4 7.2 4.5 7.2 7.2 9.3 12 12 12zm0 2.4c-3.2 0-9.6 1.6-9.6 4.8v2.4h19.2v-2.4c0-3.2-6.4-4.8-9.6-4.8z'/></svg>",
    flame: "<svg viewBox='0 0 24 24'><path d='M13.5.7s.7 2.6.7 4.8c0 2-1.3 3.7-3.4 3.7-2 0-3.6-1.7-3.6-3.7v-.3C5.2 7.6 4 10.6 4 14c0 4.4 3.6 8 8 8s8-3.6 8-8C20 8.6 17.4 3.8 13.5.7zM11.7 19c-1.8 0-3.2-1.4-3.2-3.1 0-1.6 1-2.8 2.8-3.1 1.8-.4 3.6-1.2 4.6-2.6.4 1.3.6 2.6.6 4 0 2.6-2.1 4.8-4.8 4.8z'/></svg>",
    trophy: ICON.trophy, home: ICON.home,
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
      return "<a class='gm' href='" + g.url + "'><img src='" + SITE + "/art/" + g.guide + "-poster.webp' alt='' loading='lazy'><span>" + esc(g.name) + "</span>" +
        (played ? "<em>&#10003; Played</em>" : inChallenge ? "<b>Today</b>" : "") + "</a>";
    }
    function draw(st) {
      var three = (st && st.seven) || sevenToday(), today = (st && st.today) || [], fav = (st && st.favs) || [];
      var byArt = function (a) { return GAMES.filter(function (g) { return g.art === a; })[0]; };
      var favGames = fav.map(byArt).filter(Boolean);
      var challenge = three.map(byArt).filter(Boolean);
      var rest = GAMES.filter(function (g) { return three.indexOf(g.art) < 0 && fav.indexOf(g.art) < 0; });
      var games = root.querySelector(".games");
      if (games) games.innerHTML =
        (favGames.length ? "<p class='lbl'>&#9733; Your favourites</p>" + favGames.map(function (g) { return gameRow(g, today, three.indexOf(g.art) >= 0); }).join("") : "") +
        "<p class='lbl'>Today's Daily Challenge</p>" + challenge.map(function (g) { return gameRow(g, today, true); }).join("") +
        "<p class='lbl'>All games</p>" + rest.map(function (g) { return gameRow(g, today, false); }).join("");
    }
    root.innerHTML = "<style>" + MENU_CSS + "</style><div class='back'></div>" +
      "<nav class='panel' role='dialog' aria-modal='true' aria-label='Menu'>" +
        "<div class='top'>" + (member
          ? "<a class='acct' href='" + SITE + "/me/'>" + MI.user + "My profile</a>"
          : "<a class='acct' href='" + SITE + "/me/'>" + MI.user + "Join free</a><a class='login' href='" + joinUrl("login") + "'>Log in</a>") +
        "<button class='x' type='button' aria-label='Close menu'>&times;</button></div>" +
        "<div class='scroll'>" +
          "<button class='sec' type='button' aria-expanded='" + menuOpenGames + "'>Play today's games <i aria-hidden='true'>&#8963;</i></button>" +
          "<div class='games'" + (menuOpenGames ? "" : " hidden") + "></div>" +
          "<a class='cta' href='" + SITE + "/#challenge'>&#11088; Play the Daily Challenge</a>" +
          "<a class='it hot' href='" + SITE + "/#challenge'>" + MI.flame + "Daily Challenge</a>" +
          "<a class='it' href='" + SITE + "/me/'>" + MI.me + "My profile" + (member ? "" : "<small>Members</small>") + "</a>" +
          "<a class='it' href='" + SITE + "/me/#boards'>" + MI.trophy + "Leaderboards</a>" +
          "<a class='it' href='" + SITE + "/question/'>" + MI.q + "Daily question</a>" +
          "<a class='it' href='" + SITE + "/games/'>" + MI.book + "Game guides</a>" +
          "<a class='it' href='" + SITE + "/tips/'>" + MI.bulb + "Tips</a>" +
          "<a class='it' href='" + SITE + "/about/'>" + MI.info + "About</a>" +
          "<a class='it' href='" + SITE + "/contact/'>" + MI.chat + "Send feedback</a>" +
          "<p class='foot'><a href='" + SITE + "/privacy/'>Privacy</a> &middot; <a href='" + SITE + "/terms/'>Terms</a></p>" +
        "</div></nav>";
    document.body.appendChild(menuHost);
    document.documentElement.style.overflow = "hidden";
    draw(lastStatus);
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


  // ---------- "New game" alert: guests and members, on the site's pages (games show it on the finish card) ----------
  // A small card in the corner, shown until it's tapped or closed (at most 3 visits), once per new game.
  (function newGameAlert() {
    if (current || /^\/(admin|a|join)\//.test(location.pathname) || !/(^|\.)bgameworld\.com$|^127\.0\.0\.1$|^localhost$/.test(location.hostname)) return;
    var g = GAMES.filter(function (x) { return x.art === NEW_GAMES[0]; })[0];
    if (!g || location.pathname.indexOf("/play/" + g.guide + "/") === 0) return;
    var key = "bgw-new:" + g.art, n = parseInt(store(key) || "0", 10);
    if (n < 0 || n >= 3) return;
    // Shown only once the visitor starts using the page (a scroll or a tap), never as a pop-up on arrival.
    var shown = false;
    function go() {
      if (shown) return; shown = true;
      removeEventListener("scroll", go); removeEventListener("pointerdown", go);
      store(key, String(n + 1));
      later();
    }
    addEventListener("scroll", go, { passive: true }); addEventListener("pointerdown", go);
    function later() { setTimeout(function () {
      if (document.querySelector('[role="dialog"][aria-modal="true"]')) return;
      var host = document.createElement("div");
      host.setAttribute("data-bgw", "new-game");
      var root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
      root.innerHTML = "<style>:host{all:initial}" +
        ".t{position:fixed;z-index:900;right:16px;bottom:16px;width:min(360px,calc(100vw - 32px));display:flex;gap:12px;align-items:center;padding:12px 40px 12px 12px;border-radius:14px;background:#FFF7E8;color:#2B2116;border-left:6px solid #17694A;" +
        "box-shadow:0 18px 50px -12px rgba(0,0,0,.6);font:14px/1.35 'Libre Franklin',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;animation:in .35s ease-out}" +
        "@keyframes in{from{transform:translateY(20px);opacity:0}}@media (prefers-reduced-motion:reduce){.t{animation:none}}" +
        "img{width:64px;height:64px;border-radius:8px;object-fit:cover;flex:none;background:#24123a}" +
        "i{display:block;font-style:normal;font-size:12.5px;font-weight:700;color:#17694A}" +
        "b{display:block;margin:2px 0 1px;font:700 18px/1.15 'Zilla Slab',Rockwell,Georgia,serif;color:#1d150c}small{display:block;color:#5d4f3d}" +
        "a.go{display:inline-block;margin-top:8px;padding:7px 15px;border-radius:999px;background:#17694A;color:#fff;font-weight:800;text-decoration:none;font-size:13px}a.go:hover{background:#7A0D22}" +
        "button{position:absolute;top:6px;right:6px;width:32px;height:32px;border:0;border-radius:50%;background:transparent;color:#5d4f3d;font-size:20px;cursor:pointer}button:hover{background:#F1E4CC}" +
        "@media (max-width:560px){.t{left:16px;right:16px;width:auto}}</style>" +
        "<div class='t' role='status'><img src='" + SITE + "/art/" + g.guide + "-poster.webp' alt=''><div><i>New game</i><b>" + esc(g.name) + "</b><small>" + esc(g.line) + " Free, a new picture every day.</small>" +
        "<a class='go' href='" + g.url + "?ref=new-alert'>Play it now</a></div><button type='button' aria-label='Close'>&times;</button></div>";
      document.body.appendChild(host);
      root.querySelector("button").onclick = function () { store(key, "-1"); host.remove(); };
      root.querySelector("a.go").onclick = function () { store(key, "-1"); };
    }, 1200); }
  })();

  // ---------- for pages ----------
  // ---------- notification bell: messages from BGameWorld to guests and members (bell_inbox) ----------
  // A bell in the page's top bar with a red count; a tap opens the inbox. Never a pop-up. Pages place it with
  // <span data-bgw-bell></span>, or it goes at the end of nav[aria-label="Site"]. Game pages show a new message on the
  // finish card instead (playNext). Messages are written on /admin/#messages. Visitors without an account see the
  // everyone/guests messages, with what they've read kept in this browser.
  var bell = { items: [], unread: 0, spots: [], panel: null, loaded: null };
  var BELL_SVG = "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>" +
    "<path d='M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9'/><path d='M10.3 21a1.94 1.94 0 0 0 3.4 0'/></svg>";
  function bellLocal() { try { return JSON.parse(store("bgw-bell-read") || "[]") || []; } catch (e) { return []; } }
  function bellLoad() {
    if (bell.loaded) return bell.loaded;
    var s = session();
    var ask = token() || (s && s.refresh_token) ? playerToken().then(function (t) { return t ? rpc("bell_inbox", {}, t) : null; })
      : authFetch("/rest/v1/rpc/bell_inbox", "POST", {}, null).then(function (r) { return r.ok ? r.j : null; });
    bell.loaded = ask.then(function (r) {
      if (!r) return null;
      bell.anon = !token();
      bell.items = r.items || [];
      var local = bellLocal();
      bell.unread = bell.anon ? bell.items.filter(function (m) { return local.indexOf(m.id) < 0; }).length : (r.unread || 0);
      bellPaint();
      return r;
    }).catch(function () { return null; });
    return bell.loaded;
  }
  function bellLink(m) {
    if (!m.link_url) return "";
    try {
      var u = new URL(m.link_url, ON_SITE ? location.origin : SITE);
      if (/(^|\.)bgameworld\.com$/.test(u.hostname) || u.origin === location.origin) {
        if (!u.searchParams.has("utm_source")) { u.searchParams.set("utm_source", "site"); u.searchParams.set("utm_medium", "bell"); }
        if (!u.searchParams.has("utm_content")) u.searchParams.set("utm_content", "bell-" + m.id);
        if (/^\/pass\//.test(u.pathname) && !u.searchParams.has("utm_campaign")) u.searchParams.set("utm_campaign", "ladder-pass");
      }
      return u.toString();
    } catch (e) { return ""; }
  }
  function bellAgo(t) {
    var s = (Date.now() - new Date(t)) / 1000;
    if (s < 3600) return s < 120 ? "Just now" : Math.round(s / 60) + " min ago";
    if (s < 86400) return Math.round(s / 3600) + " h ago";
    if (s < 7 * 86400) return Math.round(s / 86400) + (s < 2 * 86400 ? " day ago" : " days ago");
    return new Date(t).toLocaleDateString([], { month: "short", day: "numeric" });
  }
  var BELL_CSS = ":host{display:inline-flex;align-items:center;vertical-align:middle}" +
    "button.b{position:relative;display:grid;place-items:center;width:40px;height:40px;margin:-6px 0;padding:0;border:0;border-radius:12px;background:transparent;color:inherit;cursor:pointer}" +
    "button.b:hover{background:rgba(128,128,128,.16)}button.b:focus-visible{outline:3px solid #A855F7;outline-offset:2px}" +
    "button.b svg{width:24px;height:24px}" +
    ".n{position:absolute;top:3px;right:1px;box-sizing:border-box;min-width:17px;height:17px;padding:0 4px;border-radius:999px;background:#E5484D;color:#fff;font:800 10.5px/17px system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;text-align:center;box-shadow:0 0 0 2px var(--bgw-bell-ring,#fff)}" +
    "@media (prefers-reduced-motion:no-preference){.n.pop{animation:p .5s ease-out}@keyframes p{0%{transform:scale(.4)}60%{transform:scale(1.15)}}}";
  function bellPaint() {
    bell.spots.forEach(function (sp) {
      var b = sp.root.querySelector("button.b"), n = sp.root.querySelector(".n");
      b.setAttribute("aria-label", bell.unread ? "Messages, " + bell.unread + " new" : "Messages");
      b.setAttribute("aria-expanded", String(!!bell.panel));
      if (bell.unread) {
        if (!n) { b.insertAdjacentHTML("beforeend", "<span class='n pop' aria-hidden='true'></span>"); n = sp.root.querySelector(".n"); }
        n.textContent = bell.unread > 9 ? "9+" : String(bell.unread);
      } else if (n) n.remove();
    });
  }
  function bellMount(spot) {
    var root = spot.attachShadow ? spot.attachShadow({ mode: "open" }) : spot;
    root.innerHTML = "<style>" + BELL_CSS + "</style><button type='button' class='b' aria-haspopup='dialog' aria-expanded='false' aria-label='Messages'>" + BELL_SVG + "</button>";
    var sp = { el: spot, root: root };
    root.querySelector("button.b").onclick = function (e) { e.stopPropagation(); if (bell.panel) bellClose(); else bellOpen(spot); };
    bell.spots.push(sp);
  }
  var PANEL_CSS = ":host{all:initial}" +
    ".pn{position:fixed;z-index:950;width:min(380px,calc(100vw - 16px));max-height:min(72vh,560px);display:flex;flex-direction:column;border-radius:16px;background:#fff;color:#1d1a22;" +
    "box-shadow:0 22px 60px -14px rgba(0,0,0,.55),0 0 0 1px rgba(0,0,0,.08);font:15px/1.45 'Libre Franklin',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;overflow:hidden;animation:in .18s ease-out}" +
    "@keyframes in{from{transform:translateY(-6px);opacity:0}}@media (prefers-reduced-motion:reduce){.pn{animation:none}}" +
    ".hd{display:flex;align-items:center;justify-content:space-between;padding:14px 10px 10px 18px;border-bottom:1px solid #eee8f3}" +
    ".hd b{font:700 19px/1.1 'Zilla Slab',Rockwell,Georgia,serif}" +
    ".pn:focus{outline:none}.x{width:40px;height:40px;border:0;border-radius:50%;background:transparent;font-size:24px;line-height:1;color:#5b5363;cursor:pointer}.x:hover{background:#f3eef8}" +
    ".x:focus-visible,a.go:focus-visible{outline:3px solid #A855F7;outline-offset:2px}" +
    "ul{list-style:none;margin:0;padding:6px 0;overflow-y:auto}" +
    "li{position:relative;padding:12px 18px 14px 34px}li+li{border-top:1px solid #f1ecf5}" +
    "li.new::before{content:'';position:absolute;left:15px;top:19px;width:9px;height:9px;border-radius:50%;background:#A855F7}" +
    "li b{display:block;font-weight:800;font-size:15.5px}li p{margin:3px 0 0;color:#4a4352;white-space:pre-line}" +
    "li small{display:block;margin-top:6px;font-size:12.5px;color:#8a8292}li .you{color:#7C3AED;font-weight:700}" +
    "a.go{display:inline-block;margin-top:9px;padding:8px 16px;border-radius:999px;background:#121212;color:#fff;font-weight:800;font-size:14px;text-decoration:none}a.go:hover{background:#333}" +
    ".em{margin:0;padding:22px 18px 24px;color:#5b5363}.em b{display:block;color:#1d1a22;margin-bottom:4px}" +
    ".ft{margin:0;padding:10px 18px 14px;border-top:1px solid #eee8f3;font-size:13.5px;color:#5b5363}.ft a{color:#7C3AED;font-weight:700}";
  function bellOpen(anchor) {
    bellClose();
    var host = document.createElement("div");
    host.setAttribute("data-bgw", "bell-panel");
    var root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
    var items = bell.items, local = bellLocal();
    var isNew = function (m) { return bell.anon ? local.indexOf(m.id) < 0 : !m.read; };
    root.innerHTML = "<style>" + PANEL_CSS + "</style><div class='pn' role='dialog' aria-label='Messages from BGameWorld'>" +
      "<div class='hd'><b>Messages</b><button type='button' class='x' aria-label='Close'>&times;</button></div>" +
      (items.length ? "<ul>" + items.map(function (m) {
        var href = bellLink(m);
        return "<li class='" + (isNew(m) ? "new" : "") + "'><b>" + esc(m.title) + "</b>" + (m.body ? "<p>" + esc(m.body) + "</p>" : "") +
          (href ? "<a class='go' data-id='" + m.id + "' href='" + esc(href) + "'>" + esc(m.link_label || "Open") + "</a>" : "") +
          "<small>" + (m.personal ? "<span class='you'>Just for you</span> &middot; " : "") + esc(bellAgo(m.at)) + "</small></li>";
      }).join("") + "</ul>"
        : "<p class='em'><b>No messages right now</b>News about new games and offers from BGameWorld will show up here.</p>") +
      (registered() ? "" : "<p class='ft'>Messages for guests stay on this device. <a href='" + esc(joinUrl()) + "'>Join free</a> to get them everywhere.</p>") +
      "</div>";
    document.body.appendChild(host);
    var pn = root.querySelector(".pn");
    // Under the bell, kept on screen
    var r = anchor ? anchor.getBoundingClientRect() : { bottom: 12, right: innerWidth - 8 };
    var w = pn.offsetWidth, left = Math.min(Math.max(8, r.right - w), innerWidth - w - 8);
    pn.style.top = Math.max(8, Math.round(r.bottom + 8)) + "px";
    pn.style.left = Math.round(left) + "px";
    bell.panel = host;
    root.querySelector(".x").onclick = bellClose;
    root.querySelectorAll("a.go").forEach(function (a) {
      a.onclick = function () {
        var id = +a.getAttribute("data-id"), t = token();
        if (t) authFetch("/rest/v1/rpc/bell_click", "POST", { p_id: id }, t, true);
      };
    });
    pn.setAttribute("tabindex", "-1"); pn.focus({ preventScroll: true });
    // read now
    if (items.length) {
      var ids = items.map(function (m) { return m.id; });
      store("bgw-bell-read", JSON.stringify(ids.concat(local.filter(function (i) { return ids.indexOf(i) < 0; })).slice(0, 60)));
      if (!bell.anon) rpc("bell_open", { p_ids: null });
      items.forEach(function (m) { m.read = true; });
    }
    bell.unread = 0;
    bellPaint();
  }
  function bellClose() {
    if (!bell.panel) return;
    bell.panel.remove(); bell.panel = null; bellPaint();
  }
  document.addEventListener("click", function (e) {
    if (bell.panel && !bell.panel.contains(e.target) && !bell.spots.some(function (s) { return s.el.contains(e.target); })) bellClose();
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && bell.panel) bellClose(); });
  addEventListener("resize", function () { if (bell.panel) bellClose(); });
  (function bellStart() {
    if (/^\/(admin|a|join|play)\//.test(location.pathname) || !/(^|\.)bgameworld\.com$|^127\.0\.0\.1$|^localhost$/.test(location.hostname)) return;
    if (current) return; // a game: its finish card shows new messages
    var spots = [].slice.call(document.querySelectorAll("[data-bgw-bell]"));
    if (!spots.length) {
      var nav = document.querySelector('nav[aria-label="Site"]');
      if (!nav) return;
      var sp = document.createElement("span");
      sp.setAttribute("data-bgw-bell", "");
      nav.appendChild(sp);
      spots = [sp];
    }
    spots.forEach(bellMount);
    bellLoad().then(function () { if (/[?&]bell=1\b/.test(location.search)) bellOpen(spots[0]); });
  })();

  window.bgwAccount = {
    join: mountJoin, member: registered, status: status, rpc: rpc, logStep: logStep, games: GAMES,
    // For pages that need the player even on a first visit (the Ladder Pass page): makes a guest if needed.
    rpcAsPlayer: function (name, args) { return playerToken().then(function (t) { return t ? rpc(name, args, t) : null; }); },
    email: function () { var s = session(); return s && s.user && !s.user.is_anonymous ? s.user.email || null : null; },
  };
  try { window.dispatchEvent(new CustomEvent("bgw:account-ready")); } catch (e) { /* old browser */ }

})();
