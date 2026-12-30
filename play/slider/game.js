/* BGameWorld Picture Slider: a sliding-tile picture puzzle.

   The picture is cut into a 3x3, 4x4 or 5x5 grid with one tile missing. Tap a
   tile in the same row or column as the gap to slide it (and any tiles between)
   into the gap; swipe or use the arrow keys too. Put the picture back together.

   Pictures come from Unsplash (/play/pictures.js, shared with the Jigsaw). Every
   day has its own picture and its own shuffle, the same for everyone, so times
   and moves can be compared. The shuffle is a random walk of the gap from the
   solved picture, so it can always be solved. */
(function () {
  "use strict";

  var PIX = window.BGW_PICTURES, PICTURES = PIX.list;
  var $ = function (id) { return document.getElementById(id); };
  var boardEl = $("board"), tilesEl = $("tiles");

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function dayKey() { var d = new Date(); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function fmt(sec) { sec = Math.max(0, Math.round(sec)); var m = Math.floor(sec / 60); return m + ":" + pad(sec % 60); }
  function store(k, v) {
    try { if (v === undefined) return JSON.parse(localStorage.getItem(k) || "null"); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; }
  }
  function seedOf(str) { var h = 2166136261; for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { // mulberry32
    return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  var today = PIX.today(2); // start somewhere else in the list than the Jigsaw does
  var state = { pic: today, n: +(store("slider-size") || 4), custom: null };
  if ([3, 4, 5].indexOf(state.n) < 0) state.n = 4;
  var board = [], moves = 0, solved = false, imgUrl = "";
  var timer = { acc: 0, since: 0, id: 0 };

  // ------------------------------------------------------------------ timer
  function elapsed() { return timer.acc + (timer.since ? (Date.now() - timer.since) / 1000 : 0); }
  function tick() { $("time").textContent = fmt(elapsed()); }
  function startTimer() { if (timer.since || solved) return; timer.since = Date.now(); timer.id = setInterval(tick, 500); }
  function stopTimer() { if (timer.since) { timer.acc = elapsed(); timer.since = 0; } clearInterval(timer.id); tick(); }
  document.addEventListener("visibilitychange", function () { if (document.hidden && timer.since) { stopTimer(); save(); } });

  // ------------------------------------------------------------------ puzzle
  function key() { return state.custom ? "slider:own:" + state.custom + ":" + state.n : "slider:" + dayKey() + ":" + state.pic.slug + ":" + state.n; }
  function save() { var k = key(); if (k) store(k, { b: board, m: moves, t: Math.round(elapsed()), s: solved }); }
  function gapIndex() { return board.indexOf(state.n * state.n - 1); }
  function isSolved() { for (var i = 0; i < board.length; i++) if (board[i] !== i) return false; return true; }
  function shuffle() {
    var n = state.n, N = n * n, r = rng(seedOf(dayKey() + ":" + (state.custom ? "own" + state.custom : state.pic.slug) + ":" + n));
    board = []; for (var i = 0; i < N; i++) board.push(i);
    var g = N - 1, prev = -1, steps = N * 30;
    for (var s = 0; s < steps || isSolved(); s++) {
      var x = g % n, y = (g / n) | 0, opts = [];
      if (x > 0) opts.push(g - 1); if (x < n - 1) opts.push(g + 1); if (y > 0) opts.push(g - n); if (y < n - 1) opts.push(g + n);
      opts = opts.filter(function (o) { return o !== prev; });
      var t = opts[(r() * opts.length) | 0];
      board[g] = board[t]; board[t] = N - 1; prev = g; g = t;
    }
  }
  function build(fresh) {
    stopTimer(); timer.acc = 0; solved = false; moves = 0;
    var saved = !fresh && key() ? store(key()) : null;
    if (saved && saved.b && saved.b.length === state.n * state.n) { board = saved.b; moves = saved.m || 0; timer.acc = saved.t || 0; solved = !!saved.s; }
    else shuffle();
    tick(); render(true); status(); syncControls();
  }

  function render(instant) {
    var n = state.n, N = n * n, size = 100 / n;
    boardEl.style.setProperty("--n", n);
    boardEl.classList.toggle("instant", !!instant);
    boardEl.classList.toggle("solved", solved);
    if (tilesEl.children.length !== N) {
      tilesEl.innerHTML = "";
      for (var id = 0; id < N; id++) {
        var t = document.createElement("button");
        t.type = "button"; t.className = "tile"; t.dataset.id = id;
        var cx = id % n, cy = (id / n) | 0;
        t.style.width = t.style.height = size + "%";
        t.style.backgroundSize = (n * 100) + "% " + (n * 100) + "%";
        t.style.backgroundPosition = (n > 1 ? cx / (n - 1) * 100 : 0) + "% " + (n > 1 ? cy / (n - 1) * 100 : 0) + "%";
        t.innerHTML = "<span>" + (id + 1) + "</span>";
        if (id === N - 1) t.classList.add("gap");
        tilesEl.appendChild(t);
      }
    }
    [].forEach.call(tilesEl.children, function (t) {
      var id = +t.dataset.id, at = board.indexOf(id);
      t.style.backgroundImage = imgUrl ? 'url("' + imgUrl + '")' : "";
      t.style.transform = "translate(" + (at % n) * 100 + "%," + ((at / n) | 0) * 100 + "%)";
      t.classList.toggle("home", at === id);
      t.setAttribute("aria-label", "Tile " + (id + 1) + (at === id ? ", in place" : ""));
      t.tabIndex = id === N - 1 ? -1 : 0;
    });
    if (instant) requestAnimationFrame(function () { requestAnimationFrame(function () { boardEl.classList.remove("instant"); }); });
  }
  function status() {
    var n = state.n, home = 0;
    for (var i = 0; i < board.length - 1; i++) if (board[i] === i) home++;
    $("moves").textContent = moves;
    $("count").textContent = solved ? "Solved in " + fmt(timer.acc) + " and " + moves + " moves" : home + " of " + (n * n - 1) + " tiles in place";
    $("meter").style.width = (solved ? 100 : home / (n * n - 1) * 100) + "%";
  }

  // Slide the tile at index i (and those between it and the gap) towards the gap.
  function slide(i) {
    if (solved || i < 0 || i >= board.length) return false;
    var n = state.n, g = gapIndex(), gx = g % n, gy = (g / n) | 0, x = i % n, y = (i / n) | 0, step;
    if (i === g || (x !== gx && y !== gy)) return false;
    step = x === gx ? (y > gy ? n : -n) : (x > gx ? 1 : -1);
    startTimer();
    for (var k = g; k !== i; k += step) { board[k] = board[k + step]; board[k + step] = n * n - 1; moves++; }
    render(false); status(); save();
    if (isSolved()) finish();
    return true;
  }
  // Arrow keys and swipes move the tile next to the gap in that direction into it.
  function push(dx, dy) {
    var n = state.n, g = gapIndex(), gx = g % n, gy = (g / n) | 0, x = gx - dx, y = gy - dy;
    if (x < 0 || y < 0 || x >= n || y >= n) return false;
    return slide(y * n + x);
  }

  var down = null;
  tilesEl.addEventListener("pointerdown", function (e) { down = { x: e.clientX, y: e.clientY, t: e.target.closest(".tile") }; });
  tilesEl.addEventListener("pointerup", function (e) {
    if (!down) return;
    var dx = e.clientX - down.x, dy = e.clientY - down.y, t = down.t; down = null;
    if (Math.max(Math.abs(dx), Math.abs(dy)) > 24) {
      if (Math.abs(dx) > Math.abs(dy)) push(dx > 0 ? 1 : -1, 0); else push(0, dy > 0 ? 1 : -1);
    } else if (t) slide(board.indexOf(+t.dataset.id));
  });
  tilesEl.addEventListener("click", function (e) { // keyboard Enter/Space on a focused tile
    if (e.detail === 0) { var t = e.target.closest(".tile"); if (t) slide(board.indexOf(+t.dataset.id)); }
  });
  boardEl.addEventListener("touchmove", function (e) { e.preventDefault(); }, { passive: false });
  document.addEventListener("keydown", function (e) {
    if (e.target.closest && e.target.closest("input,textarea,dialog[open]")) return;
    var d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (d && push(d[0], d[1])) e.preventDefault();
  });

  // ------------------------------------------------------------------ finishing
  function finish() {
    solved = true; stopTimer(); save(); render(false); status();
    var t = Math.round(timer.acc), bk = "slider-best:" + state.n, best = store(bk) || null;
    var isBest = !best || t < best.t || (t === best.t && moves < best.m);
    if (isBest) { best = { t: t, m: moves }; store(bk, best); }
    var what = state.custom ? "your own picture" : state.pic === today ? "today's picture" : state.pic.name;
    $("done-p").textContent = "You put " + what + " back together" + (isBest ? ", a new best for " + state.n + "×" + state.n + "!" : ".");
    $("done-time").textContent = fmt(t); $("done-moves").textContent = moves; $("done-best").textContent = fmt(best.t);
    $("share").textContent = "Share my time";
    setTimeout(function () { var dlg = $("done"); if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", ""); }, 900);
  }
  $("done").addEventListener("close", function () {
    window.dispatchEvent(new CustomEvent("bgw:finished", { detail: { game: "slider" } }));
  });
  $("share").addEventListener("click", function () {
    var text = "I solved " + (state.pic === today && !state.custom ? "today's" : "a") + " BGameWorld Picture Slider (" + state.n + "×" + state.n + ") in " + fmt(timer.acc) + " and " + moves + " moves.";
    var url = "https://bgameworld.com/play/slider/?ref=share", btn = this;
    function copy() { if (navigator.clipboard) navigator.clipboard.writeText(text + " " + url).then(function () { btn.textContent = "Copied!"; }, function () { btn.textContent = "Couldn't copy"; }); }
    if (navigator.share) navigator.share({ title: "Picture Slider", text: text, url: url }).catch(function (e) { if (!e || e.name !== "AbortError") copy(); });
    else copy();
  });
  $("again").addEventListener("click", function () {
    var i = PICTURES.indexOf(state.pic), next = PICTURES[(i + 1) % PICTURES.length];
    $("done").close(); choose(next); window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // ------------------------------------------------------------------ controls
  function syncControls() {
    [].forEach.call($("sizes").children, function (b) { b.setAttribute("aria-pressed", +b.dataset.size === state.n); });
    [].forEach.call($("pics").children, function (b) { b.setAttribute("aria-pressed", !state.custom && b.dataset.slug === state.pic.slug); });
    var name = state.custom ? "Your photo" : state.pic.name;
    $("sub").textContent = state.custom ? "Your own photo" : state.pic === today
      ? new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }) + " · " + name : name;
    $("refname").textContent = name;
    $("reflabel").textContent = state.custom ? "YOUR PHOTO" : state.pic === today ? "TODAY'S PICTURE" : "THIS PICTURE";
    $("refkind").textContent = state.custom ? "" : state.pic.kind === "toon" ? "Cartoon" : "Real photo";
    $("credit").innerHTML = state.custom ? "Your photo stays on your device." : PIX.credit(state.pic);
    $("refpic").src = imgUrl;
    $("ownswitch").hidden = !state.custom; $("refnote").hidden = !!state.custom;
  }
  $("sizes").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b || +b.dataset.size === state.n) return;
    save(); state.n = +b.dataset.size; store("slider-size", state.n); tilesEl.innerHTML = ""; build();
  });
  $("nums").addEventListener("click", function () {
    var on = !boardEl.classList.contains("nums"); boardEl.classList.toggle("nums", on); this.setAttribute("aria-pressed", on); store("slider-nums", on);
  });
  if (store("slider-nums")) { boardEl.classList.add("nums"); $("nums").setAttribute("aria-pressed", "true"); }
  var peekBtn = $("peek");
  function peek(on) { boardEl.classList.toggle("peek", on); peekBtn.setAttribute("aria-pressed", on); }
  peekBtn.addEventListener("pointerdown", function () { peek(true); });
  ["pointerup", "pointerleave", "pointercancel"].forEach(function (ev) { peekBtn.addEventListener(ev, function () { peek(false); }); });
  peekBtn.addEventListener("keydown", function (e) { if (e.key === " " || e.key === "Enter") { e.preventDefault(); peek(true); } });
  peekBtn.addEventListener("keyup", function () { peek(false); });
  $("restart").addEventListener("click", function () { var k = key(); if (k) try { localStorage.removeItem(k); } catch (e) {} build(true); });

  PICTURES.forEach(function (pic) {
    var b = document.createElement("button"); b.type = "button"; b.dataset.slug = pic.slug;
    b.setAttribute("aria-label", pic.name + (pic === today ? ", today's picture" : ""));
    b.innerHTML = '<img src="' + PIX.src(pic, 240, 240, 60) + '" alt="" width="240" height="240" loading="lazy">' +
      (pic === today ? '<span class="tag">Today</span>' : '<span class="tag kind">' + (pic.kind === "toon" ? "Cartoon" : "Real") + "</span>");
    b.addEventListener("click", function () { if (state.custom || pic !== state.pic) { choose(pic); window.scrollTo({ top: 0, behavior: "smooth" }); } });
    $("pics").appendChild(b);
  });

  function loadImage(url) {
    return new Promise(function (ok, fail) { var im = new Image(); im.onload = function () { ok(im); }; im.onerror = fail; im.src = url; });
  }
  function choose(pic) {
    save(); boardEl.classList.add("loading");
    var url = PIX.src(pic, 900, 900);
    return loadImage(url).then(function () {
      state.custom = null; OWN.mark(false);
      state.pic = pic; imgUrl = url; boardEl.classList.remove("loading"); build();
    }, function () { boardEl.classList.remove("loading"); $("count").textContent = "That picture didn't load. Check your connection and try again."; });
  }
  // Your own photo: from the gallery, the camera, a drop or a paste (see BGW_OWN in /play/pictures.js).
  // The tiles use the middle square of it, so nothing is stretched.
  var OWN = window.BGW_OWN;
  function useOwn(data) {
    return loadImage(data).then(function (im) {
      var c = document.createElement("canvas"), s = Math.min(im.width, im.height); c.width = c.height = Math.min(900, s);
      c.getContext("2d").drawImage(im, (im.width - s) / 2, (im.height - s) / 2, s, s, 0, 0, c.width, c.height);
      save(); OWN.keep(data); OWN.mark(true);
      state.custom = OWN.id(data); imgUrl = c.toDataURL("image/jpeg", 0.88);
      boardEl.classList.remove("loading"); build(); window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  function useFile(f) {
    $("count").textContent = "Opening your photo…";
    OWN.fromFile(f).then(useOwn).catch(function () { $("count").textContent = "That file couldn't be opened as a picture. Try a JPG or PNG."; });
  }
  ["photo", "camera", "photo2"].forEach(function (id) {
    var inp = $(id); if (!inp) return;
    inp.addEventListener("change", function () { var f = this.files && this.files[0]; if (f) useFile(f); this.value = ""; });
  });
  OWN.listen(useFile);

  // Read-only hook for automated tests.
  window.__slider = { board: function () { return board.slice(); }, n: function () { return state.n; }, slide: slide };

  if (OWN.wanted()) useOwn(OWN.get()).catch(function () { choose(today); }); else choose(PIX.fromLink() || today);
})();
