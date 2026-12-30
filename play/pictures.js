/* BGameWorld pictures from Unsplash, shared by the Daily Jigsaw and the Picture Slider.

   Every picture is free under the Unsplash License, hot-linked from Unsplash's
   own image server (images.unsplash.com, which allows canvas use), and the
   photographer is credited wherever it's shown. To add one: find it on
   unsplash.com, record a download through the Unsplash API, and add a row.

   kind: "real" for a real photo, "toon" for a cartoon look (toys, figurines,
   3D renders and illustrations). The list alternates so days alternate too. */
(function () {
  "use strict";
  var P = [
    ["red-fox", "Fox in the Snow", "real", "photo-1753638182474-37a3af427e58", "Cody Boileau", "cboileau"],
    ["snowman-presents", "Snowman and Presents", "toon", "photo-1703977787647-9146ddb11b0f", "Zanxinz Z", "zanxinz"],
    ["santa-pup", "Santa Pup", "real", "photo-1671656589045-98e33c916f6c", "Natalia Makarenko", "nataliegraphy"],
    ["bauble-tree", "Bauble Tree", "toon", "vector-1768096901127-7537178eef07", "Carlos Cano", "carloskno"],
    ["snowy-house", "Lights in the Snow", "real", "photo-1638866109757-9cf3af612f57", "Ivan Stepanov", "evil_bumblebee"],
    ["nutcrackers", "The Nutcrackers", "toon", "photo-1769776924401-42ca5db220b6", "Haberdoedas", "haberdoedas"],
    ["cocoa-cookies", "Cocoa and Cookies", "real", "photo-1766240571732-5f5710269de6", "Stacy", "stacysuxx"],
    ["toy-cabin", "Little Snow Cabin", "toon", "photo-1668145898978-1f0cc14eb5d0", "Peter bo", "peterbo"],
    ["reindeer", "Reindeer", "real", "photo-1771596056480-98b4b45d05cd", "Wolfgang Hasselmann", "wolfgang_hasselmann"],
    ["party-ducks", "Party Ducks", "toon", "photo-1780424589155-e086c93d1461", "İlke Yazgan", "ilkeyazgan"],
    ["santa-ornament", "Santa in the Tree", "real", "photo-1670457607394-7b1fa3596187", "Daniel Shapiro", "dshap"],
    ["pink-pine", "Pine and Star", "toon", "vector-1768096901148-e18b84206d84", "Carlos Cano", "carloskno"],
    ["pug", "Pug and Lights", "real", "photo-1762444249691-e3a19f7e01b5", "Jackie Best", "bugsandslugs"]
  ].map(function (r) {
    return { slug: r[0], name: r[1], kind: r[2], path: r[3], by: r[4], user: r[5] };
  });
  var UTM = "?utm_source=bgameworld&utm_medium=referral";
  function src(p, w, h, q) {
    return "https://images.unsplash.com/" + p.path + "?auto=format&fit=crop&crop=entropy&w=" + w + "&h=" + h + "&q=" + (q || 75);
  }
  function credit(p) { // safe HTML: names come from the list above
    return 'Photo: <a href="https://unsplash.com/@' + p.user + UTM + '" target="_blank" rel="noopener">' + p.by +
      '</a> on <a href="https://unsplash.com/' + UTM + '" target="_blank" rel="noopener">Unsplash</a>';
  }
  // The same picture for everyone on a given day; offset lets each game start elsewhere in the list.
  var START = Date.UTC(2026, 11, 20);
  function today(offset) {
    var d = new Date(), t = Date.UTC(d.getFullYear(), d.getMonth(), d.getDate());
    var i = (Math.floor((t - START) / 864e5) + (offset || 0)) % P.length;
    return P[(i + P.length) % P.length];
  }
  // A picture asked for in the link (?pic=<slug>), so a Pin or post opens the picture it shows; else null.
  function fromLink() {
    var m = /[?&]pic=([a-z0-9-]+)/.exec(location.search), i;
    if (m) for (i = 0; i < P.length; i++) if (P[i].slug === m[1]) return P[i];
    return null;
  }
  window.BGW_PICTURES = { list: P, src: src, credit: credit, today: today, fromLink: fromLink };

  /* Your own photo, for the Jigsaw and the Slider. It never leaves the device:
     the file is shrunk to at most 1600px in a canvas and kept in this tab's
     sessionStorage, so it survives a reload and can be handed from /play/make/
     to either game (?own=1). */
  var OWN = "bgw-own-photo";
  function fromFile(file) {
    return new Promise(function (ok, fail) {
      if (!file || !/^image\//.test(file.type || "image/")) return fail(new Error("not an image"));
      var url = URL.createObjectURL(file), im = new Image();
      im.onload = function () {
        var s = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(im.naturalWidth * s)); c.height = Math.max(1, Math.round(im.naturalHeight * s));
        var x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(im, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        ok(c.toDataURL("image/jpeg", 0.86));
      };
      im.onerror = function () { URL.revokeObjectURL(url); fail(new Error("unreadable")); };
      im.src = url;
    });
  }
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i += 7) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }
  function keep(data) { try { sessionStorage.setItem(OWN, data); return true; } catch (e) { return false; } }
  function get() { try { return sessionStorage.getItem(OWN); } catch (e) { return null; } }
  function wanted() { return /[?&]own=1\b/.test(location.search) && !!get() && member(); }
  function mark(on) { // keep ?own=1 in the address so a reload reopens your photo
    try {
      var u = new URL(location.href);
      if (on) u.searchParams.set("own", "1"); else u.searchParams.delete("own");
      history.replaceState(history.state, "", u.pathname + u.search + u.hash);
    } catch (e) {}
  }

  // ---------- making your own puzzle is for members ----------
  // Same sign-in as every BGameWorld page (shared-auth.js / account.js): the
  // bgw-auth.N cookies hold the session; a guest session is "is_anonymous".
  function member() {
    var raw = "", parts = document.cookie.split("; "), i, v;
    function ck(n) { for (var j = 0; j < parts.length; j++) if (parts[j].indexOf(n + "=") === 0) return parts[j].slice(n.length + 1); return null; }
    for (i = 0; (v = ck("bgw-auth." + i)) !== null; i++) raw += v;
    try { raw = raw ? decodeURIComponent(raw) : (localStorage.getItem("bgw-auth") || ""); } catch (e) { raw = ""; }
    try { var s = JSON.parse(raw); return !!(s && s.user && !s.user.is_anonymous); } catch (e) { return false; }
  }
  // Same style as the site's other promos: cream paper, deep green, no gradients.
  var GATE_CSS = ".bgw-gate{position:fixed;inset:0;z-index:1000;display:grid;place-items:center;padding:16px;background:rgba(6,12,28,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px)}" +
    ".bgw-gate .gc{position:relative;width:min(440px,100%);max-height:calc(100vh - 32px);overflow:auto;border-radius:14px;background:#FFF7E8;color:#2B2116;padding:26px 24px 22px;text-align:left;border-top:6px solid #17694A;box-shadow:0 30px 80px -20px rgba(0,0,0,.7);font:15px/1.45 'Libre Franklin',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif}" +
    ".bgw-gate .gk{display:block;color:#17694A;font-size:13px;font-weight:700}" +
    ".bgw-gate h2{margin:4px 0 8px;font:700 25px/1.15 'Zilla Slab',Georgia,serif;color:#1d150c}.bgw-gate p{margin:0 0 14px;color:#5d4f3d}" +
    ".bgw-gate ul{margin:0 0 16px;padding:12px 14px;list-style:none;display:grid;gap:6px;color:#2B2116;font-size:14px;background:#FBF3E4;border:1px solid #EAD9B8;border-radius:10px}.bgw-gate li::before{content:'\\2713';color:#17694A;font-weight:800;margin-right:8px}" +
    ".bgw-gate .gx{position:absolute;top:10px;right:10px;width:38px;height:38px;border:0;border-radius:50%;background:transparent;color:#5d4f3d;font-size:22px;cursor:pointer}.bgw-gate .gx:hover{background:#F1E4CC}" +
    ".bgw-gate .gj{display:block;text-align:center;padding:13px 16px;border-radius:999px;background:#17694A;color:#fff;font-weight:800;text-decoration:none}.bgw-gate .gj:hover{background:#7A0D22}" +
    ".bgw-gate .gl{display:block;margin-top:12px;text-align:center;font-size:14px;color:#5d4f3d}.bgw-gate .gl a{color:#17694A;font-weight:700}";
  function gate() {
    if (document.querySelector(".bgw-gate")) return;
    var next = encodeURIComponent(location.href.split("#")[0]);
    var w = document.createElement("div");
    w.className = "bgw-gate"; w.setAttribute("role", "dialog"); w.setAttribute("aria-modal", "true"); w.setAttribute("aria-labelledby", "bgwGateT");
    w.innerHTML = "<style>" + GATE_CSS + "</style><div class='gc'><button type='button' class='gx' aria-label='Close'>&times;</button>" +
      "<span class='gk'>Members only</span><h2 id='bgwGateT'>Join free to make your own puzzle</h2>" +
      "<p>Turning your photos into jigsaws and sliders, and making word quizzes for friends, is for BGameWorld members. Joining is free and takes a minute.</p>" +
      "<ul><li>Make jigsaws and sliders from your photos</li><li>Make a word quiz to send a friend</li><li>Your streaks, badges and a spot on the leaderboards</li></ul>" +
      "<div class='gf'><a class='gj' href='/join/?next=" + next + "'>Join free</a></div>" +
      "<span class='gl'>Already a member? <a href='/join/?mode=login&next=" + next + "'>Sign in</a></span></div>";
    document.body.appendChild(w);
    var last = document.activeElement;
    function close() { w.remove(); document.removeEventListener("keydown", esc); if (last && last.focus) last.focus(); }
    function esc(e) { if (e.key === "Escape") close(); }
    document.addEventListener("keydown", esc);
    w.addEventListener("click", function (e) { if (e.target === w) close(); });
    w.querySelector(".gx").onclick = close;
    w.querySelector(".gx").focus();
    // The join form right here when the account script is ready, so nobody leaves the page.
    var A = window.bgwAccount;
    if (A && A.join) {
      var box = w.querySelector(".gf"); box.innerHTML = ""; w.querySelector(".gl").remove();
      A.join(box, { place: "make_gate", title: "Start with your email", why: "We send a 6-digit code. No password.", onDone: function () { setTimeout(function () { location.reload(); }, 600); } });
    }
    if (A && A.logStep) A.logStep("asked", "make_gate");
  }
  // Guests who tap "Choose from gallery" or "Take a photo" get the join card instead of the file picker.
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (t && t.matches && t.matches("input[type=file][data-own], label[data-own], [data-own] input[type=file]") && !member()) { e.preventDefault(); e.stopPropagation(); gate(); }
  }, true);
  // Drop a picture anywhere on the page, or paste one, to use it.
  function listen(use) {
    var over = 0;
    document.addEventListener("dragenter", function (e) { if (hasFile(e)) { over++; document.body.classList.add("dropping"); } });
    document.addEventListener("dragleave", function () { if (over && --over === 0) document.body.classList.remove("dropping"); });
    document.addEventListener("dragover", function (e) { if (hasFile(e)) e.preventDefault(); });
    document.addEventListener("drop", function (e) {
      over = 0; document.body.classList.remove("dropping");
      var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) { e.preventDefault(); if (member()) use(f); else gate(); }
    });
    document.addEventListener("paste", function (e) {
      var items = (e.clipboardData && e.clipboardData.items) || [];
      for (var i = 0; i < items.length; i++) if (items[i].kind === "file" && /^image\//.test(items[i].type)) { e.preventDefault(); if (member()) use(items[i].getAsFile()); else gate(); return; }
    });
    function hasFile(e) { return e.dataTransfer && [].indexOf.call(e.dataTransfer.types || [], "Files") >= 0; }
  }
  window.BGW_OWN = { member: member, gate: gate, fromFile: fromFile, keep: keep, get: get, wanted: wanted, mark: mark, listen: listen, id: hash };
})();
