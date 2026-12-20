/* BGameWorld Christmas Jigsaw.

   The puzzle engine is adapted from swing_puzzles by Wiktoria Parzych
   (https://github.com/wikapar/swing_puzzles, a Java Swing app), used with
   permission: a grid cut and a diagonal cut ("Shards" here), three sizes, a
   reference picture, and puzzles made from your own image. Rewritten for the
   browser: pieces are canvases cut along a path, dragged with pointer events
   (mouse and touch), and snap in when dropped close to where they belong.

   Board space is 1500 x 1000 (the pictures are 3:2). Everything is stored in
   board units and multiplied by `scale` (CSS px per board unit) to draw. */
(function () {
  "use strict";

  var W = 1500, H = 1000;
  var PIX = window.BGW_PICTURES, PICTURES = PIX.list; // Unsplash pictures, shared with the Slider (/play/pictures.js)

  var $ = function (id) { return document.getElementById(id); };
  var board = $("board"), lockedL = $("locked"), looseL = $("loose"), dragL = $("drag"), trayEl = $("tray");
  var ghost = $("ghost"), outline = $("outline").firstElementChild;

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function now() { var d = new Date(); return d; }
  function dayKey() { var d = now(); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function todayPicture() { return PIX.today(0); }

  function fmt(sec) { sec = Math.max(0, Math.round(sec)); var m = Math.floor(sec / 60); return (m < 10 ? "0" : "") + m + ":" + pad(sec % 60); }
  function store(k, v) {
    try { if (v === undefined) return JSON.parse(localStorage.getItem(k) || "null"); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; }
  }
  function seedOf(str) { var h = 2166136261; for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { // mulberry32
    return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  function r1(n) { return Math.round(n * 10) / 10; }

  // ------------------------------------------------------------------ cutting
  // One edge of a classic piece, from A to B. n = outward normal, s = +1 knob out,
  // -1 knob in, 0 flat. The knob is the same size on every edge (K) and symmetric,
  // so the neighbour drawing the same edge backwards gets exactly the same curve.
  var KNOB = [ // [x, h] control points along a unit edge, knob centred on 0.5
    [[0.42, 0], [0.43, 0.03], [0.41, 0.06]],
    [[0.36, 0.12], [0.36, 0.25], [0.50, 0.25]],
    [[0.64, 0.25], [0.64, 0.12], [0.59, 0.06]],
    [[0.57, 0.03], [0.58, 0], [0.62, 0]]
  ];
  function edge(ax, ay, bx, by, nx, ny, e, K) {
    if (!e.s) return " L" + r1(bx) + " " + r1(by);
    var L = Math.hypot(bx - ax, by - ay), ux = (bx - ax) / L, uy = (by - ay) / L;
    var k = K * e.k, c = L / 2 + e.shift * e.dir * K;
    function pt(p) { var a = c + (p[0] - 0.5) * k, h = p[1] * k * e.s; return r1(ax + ux * a + nx * h) + " " + r1(ay + uy * a + ny * h); }
    var d = " L" + pt([0.38, 0]);
    for (var i = 0; i < KNOB.length; i++) d += " C" + pt(KNOB[i][0]) + " " + pt(KNOB[i][1]) + " " + pt(KNOB[i][2]);
    return d + " L" + r1(bx) + " " + r1(by);
  }

  function classic(n, rnd) {
    var g = n === 24 ? [6, 4] : n === 96 ? [12, 8] : [8, 6], cols = g[0], rows = g[1];
    var tw = W / cols, th = H / rows, K = Math.min(tw, th), m = Math.ceil(K * 0.3);
    function mk(flat) { return flat ? { s: 0 } : { s: rnd() < 0.5 ? 1 : -1, shift: (rnd() - 0.5) * 0.12, k: 0.9 + rnd() * 0.2 }; }
    var hz = [], vt = [], r, c;
    for (r = 0; r <= rows; r++) { hz[r] = []; for (c = 0; c < cols; c++) hz[r][c] = mk(r === 0 || r === rows); }
    for (r = 0; r < rows; r++) { vt[r] = []; for (c = 0; c <= cols; c++) vt[r][c] = mk(c === 0 || c === cols); }
    function as(e, s, dir) { return e.s ? { s: e.s * s, shift: e.shift, k: e.k, dir: dir } : e; }
    var out = [];
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      var x0 = c * tw, y0 = r * th, x1 = x0 + tw, y1 = y0 + th;
      var d = "M" + r1(x0) + " " + r1(y0) +
        edge(x0, y0, x1, y0, 0, -1, as(hz[r][c], -1, 1), K) +       // top, left to right
        edge(x1, y0, x1, y1, 1, 0, as(vt[r][c + 1], 1, 1), K) +       // right, downwards
        edge(x1, y1, x0, y1, 0, 1, as(hz[r + 1][c], 1, -1), K) +      // bottom, right to left
        edge(x0, y1, x0, y0, -1, 0, as(vt[r][c], -1, -1), K) + " Z";  // left, upwards
      out.push({ d: d, bx: x0 - m, by: y0 - m, bw: tw + 2 * m, bh: th + 2 * m, snap: K * 0.28 });
    }
    return out;
  }

  // The original's diagonal division, kept to an exact piece count: slanted lines
  // from the top edge to the bottom and from the left edge to the right make a
  // grid of four-sided pieces, and each is split corner to corner into two shards.
  function shards(n, rnd) {
    var g = n === 24 ? [4, 3] : n === 96 ? [8, 6] : [6, 4], a = g[0], b = g[1];
    var sx = W / a, sy = H / b, vt = [], vb = [], hl = [], hr = [], i, j;
    for (i = 0; i <= a; i++) {
      var edgeV = i === 0 || i === a;
      vt[i] = edgeV ? i * sx : i * sx + (rnd() - 0.5) * 0.7 * sx;
      vb[i] = edgeV ? i * sx : i * sx + (rnd() - 0.5) * 0.7 * sx;
    }
    for (j = 0; j <= b; j++) {
      var edgeH = j === 0 || j === b;
      hl[j] = edgeH ? j * sy : j * sy + (rnd() - 0.5) * 0.7 * sy;
      hr[j] = edgeH ? j * sy : j * sy + (rnd() - 0.5) * 0.7 * sy;
    }
    var P = [];
    for (i = 0; i <= a; i++) {
      P[i] = [];
      for (j = 0; j <= b; j++) {
        var kv = (vb[i] - vt[i]) / H, kh = (hr[j] - hl[j]) / W;
        var x = (vt[i] + kv * hl[j]) / (1 - kv * kh), y = hl[j] + kh * x;
        P[i][j] = [x, y];
      }
    }
    var out = [];
    function tri(p) {
      var xs = p.map(function (q) { return q[0]; }), ys = p.map(function (q) { return q[1]; });
      var bx = Math.floor(Math.min.apply(0, xs)) - 2, by = Math.floor(Math.min.apply(0, ys)) - 2;
      var bw = Math.ceil(Math.max.apply(0, xs)) + 2 - bx, bh = Math.ceil(Math.max.apply(0, ys)) + 2 - by;
      var area = Math.abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) / 2;
      out.push({ d: "M" + p.map(function (q) { return r1(q[0]) + " " + r1(q[1]); }).join(" L") + " Z", bx: bx, by: by, bw: bw, bh: bh, snap: Math.sqrt(area) * 0.3 });
    }
    for (i = 0; i < a; i++) for (j = 0; j < b; j++) {
      var p00 = P[i][j], p10 = P[i + 1][j], p11 = P[i + 1][j + 1], p01 = P[i][j + 1];
      if (rnd() < 0.5) { tri([p00, p10, p11]); tri([p00, p11, p01]); } else { tri([p00, p10, p01]); tri([p10, p11, p01]); }
    }
    return out;
  }

  // ------------------------------------------------------------------ state
  var src = document.createElement("canvas"); src.width = W; src.height = H;
  var srcCtx = src.getContext("2d");
  var today = todayPicture();
  var state = { pic: today, custom: false, size: 48, cut: "classic" };
  var pieces = [], trayOrder = [], page = 0, perPage = 12, scale = 1, trayScale = 1, dpr = Math.min(2, window.devicePixelRatio || 1);
  var timer = { acc: 0, since: 0, id: 0 }, solved = false, drag = null, zTop = 1;

  var saved = store("jigsaw-settings");
  if (saved) { if ([24, 48, 96].indexOf(saved.size) >= 0) state.size = saved.size; if (saved.cut === "shards") state.cut = "shards"; }

  function key() { return state.custom ? "jigsaw:own:" + state.custom + ":" + state.cut + ":" + state.size : "jigsaw:" + (state.pic === today ? dayKey() + ":" : "") + state.pic.slug + ":" + state.cut + ":" + state.size; }
  function elapsed() { return timer.acc + (timer.since ? (Date.now() - timer.since) / 1000 : 0); }
  function tick() { $("time").textContent = fmt(elapsed()); }
  function startTimer() { if (timer.since || solved) return; timer.since = Date.now(); timer.id = setInterval(tick, 500); }
  function stopTimer() { if (timer.since) { timer.acc = elapsed(); timer.since = 0; } clearInterval(timer.id); tick(); }
  function save() {
    var k = key(); if (!k || !pieces.length) return; // nothing built yet: don't overwrite saved progress
    store(k, { locked: pieces.filter(function (p) { return p.state === "locked"; }).map(function (p) { return p.id; }), t: Math.round(elapsed()), done: solved });
  }
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) { if (timer.since) { stopTimer(); timer.resume = true; } save(); }
    else if (timer.resume) { timer.resume = false; startTimer(); }
  });
  window.addEventListener("pagehide", save);

  // ------------------------------------------------------------------ build
  function build() {
    stopTimer(); timer.acc = 0; solved = false; page = 0;
    lockedL.textContent = ""; looseL.textContent = ""; trayEl.textContent = "";
    var seed = seedOf((state.custom ? "photo" + state.custom : (state.pic === today ? dayKey() : "") + state.pic.slug) + state.cut + state.size);
    var rnd = rng(seed);
    var shapes = state.cut === "shards" ? shards(state.size, rnd) : classic(state.size, rnd);
    pieces = shapes.map(function (s, i) {
      var el = document.createElement("div"); el.className = "pc"; el.dataset.id = i;
      var cv = document.createElement("canvas"); el.appendChild(cv);
      return { id: i, d: s.d, path: new Path2D(s.d), bx: s.bx, by: s.by, bw: s.bw, bh: s.bh, snap: s.snap, state: "tray", lx: 0, ly: 0, el: el, cv: cv, drawn: 0 };
    });
    trayOrder = pieces.map(function (p) { return p.id; });
    for (var i = trayOrder.length - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)), t = trayOrder[i]; trayOrder[i] = trayOrder[j]; trayOrder[j] = t; }
    outline.setAttribute("d", shapes.map(function (s) { return s.d; }).join(" "));

    var k = key(), prog = k && store(k);
    if (prog && prog.locked) {
      prog.locked.forEach(function (id) { var p = pieces[id]; if (p) { p.state = "locked"; } });
      trayOrder = trayOrder.filter(function (id) { return pieces[id].state !== "locked"; });
      timer.acc = prog.t || 0;
      solved = !!prog.done && trayOrder.length === 0;
    }
    store("jigsaw-settings", { size: state.size, cut: state.cut });
    syncControls(); layout(true); tick();
  }

  function drawPiece(p) {
    var rs = scale * dpr, cw = Math.max(1, Math.round(p.bw * rs)), ch = Math.max(1, Math.round(p.bh * rs));
    if (p.drawn === rs) return;
    p.drawn = rs; p.cv.width = cw; p.cv.height = ch;
    var c = p.cv.getContext("2d");
    c.setTransform(rs, 0, 0, rs, -p.bx * rs, -p.by * rs);
    c.save(); c.clip(p.path); c.drawImage(src, 0, 0, W, H);
    c.lineJoin = "round";
    c.strokeStyle = "rgba(255,255,255,.38)"; c.lineWidth = 3.2 / scale; c.stroke(p.path);
    c.strokeStyle = "rgba(0,0,0,.45)"; c.lineWidth = 1.3 / scale; c.stroke(p.path);
    c.restore();
  }

  function size(p, f) { p.el.style.width = p.bw * scale * f + "px"; p.el.style.height = p.bh * scale * f + "px"; }
  function put(p) {
    var el = p.el; el.classList.remove("drag");
    if (p.state !== "tray") size(p, 1);
    if (p.state === "locked") { el.style.transform = "translate(" + p.bx * scale + "px," + p.by * scale + "px)"; el.style.zIndex = ""; if (el.parentNode !== lockedL) lockedL.appendChild(el); }
    else if (p.state === "loose") { el.style.transform = "translate(" + p.lx * scale + "px," + p.ly * scale + "px)"; if (el.parentNode !== looseL) looseL.appendChild(el); }
  }

  function layout(redraw) {
    var s = board.clientWidth / W;
    if (s <= 0) return;
    var changed = Math.abs(s - scale) > 0.002; scale = s;
    if (redraw || changed) {
      ghost.width = Math.round(board.clientWidth * dpr); ghost.height = Math.round(board.clientHeight * dpr);
      ghost.getContext("2d").drawImage(src, 0, 0, ghost.width, ghost.height);
    }
    pieces.forEach(function (p) { drawPiece(p); put(p); });
    renderTray(); progress();
  }

  function renderTray() {
    var maxW = 0, maxH = 0;
    pieces.forEach(function (p) { if (p.bw > maxW) maxW = p.bw; if (p.bh > maxH) maxH = p.bh; });
    // The box shows pieces smaller than on the board; a piece grows to full size when picked up.
    var phone = window.matchMedia("(max-width: 720px)").matches;
    var gap = phone ? 8 : 10, target = phone ? 58 : 76;
    trayScale = Math.min(1, target / (Math.max(maxW, maxH) * scale));
    var cw = Math.ceil(maxW * scale * trayScale) + 4, ch = Math.ceil(maxH * scale * trayScale) + 4;
    var width = trayEl.clientWidth || 300;
    var cols = Math.max(1, Math.floor((width + gap) / (cw + gap)));
    var rows = phone ? 2 : Math.max(2, Math.min(7, Math.floor((board.clientHeight * 0.9) / (ch + gap))));
    var stacked = phone;
    trayEl.style.gap = gap + "px";
    perPage = cols * rows;
    var pages = Math.max(1, Math.ceil(trayOrder.length / perPage));
    if (page > pages - 1) page = pages - 1;
    trayEl.style.gridTemplateColumns = "repeat(" + cols + "," + cw + "px)";
    trayEl.style.gridAutoRows = ch + "px";
    trayEl.style.minHeight = (stacked ? 2 : Math.min(rows, Math.max(1, Math.ceil(trayOrder.length / cols)))) * (ch + gap) + "px";
    trayEl.textContent = "";
    var ids = trayOrder.slice(page * perPage, page * perPage + perPage);
    ids.forEach(function (id) {
      var p = pieces[id], cell = document.createElement("div"); cell.className = "cell";
      p.el.style.transform = ""; p.el.style.zIndex = ""; p.el.classList.remove("drag"); size(p, trayScale);
      cell.appendChild(p.el); trayEl.appendChild(cell);
    });
    if (phone) document.body.style.setProperty("--trayh", ($("traycard").offsetHeight + 12) + "px");
    if (!trayOrder.length) {
      var e = document.createElement("p"); e.className = "empty";
      e.textContent = solved ? "All done. Merry Christmas!" : "Every piece is out. Finish them on the board.";
      trayEl.appendChild(e);
    }
    $("prev").disabled = page <= 0; $("next").disabled = page >= pages - 1;
    $("page").textContent = trayOrder.length ? "Page " + (page + 1) + " of " + pages : "";
    $("left").textContent = trayOrder.length + " in the box";
  }

  function progress() {
    var n = pieces.filter(function (p) { return p.state === "locked"; }).length;
    $("count").textContent = n + " of " + pieces.length + " placed";
    $("meter").style.width = (pieces.length ? n / pieces.length * 100 : 0) + "%";
  }

  // ------------------------------------------------------------------ dragging
  function onDown(e) {
    var el = e.target.closest && e.target.closest(".pc");
    if (!el || solved || drag) return;
    var p = pieces[+el.dataset.id];
    if (!p || p.state === "locked") return;
    e.preventDefault(); startTimer();
    var r = el.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
    size(p, 1); // full size in the hand, held at the same spot
    drag = { p: p, dx: fx * p.bw * scale, dy: fy * p.bh * scale, id: e.pointerId, x: e.clientX, y: e.clientY };
    el.classList.add("drag");
    el.style.zIndex = ++zTop;
    dragL.appendChild(el);
    move(e.clientX, e.clientY);
    window.addEventListener("pointermove", onMove, { passive: false });
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  }
  function move(x, y) { drag.x = x; drag.y = y; drag.p.el.style.transform = "translate(" + (x - drag.dx) + "px," + (y - drag.dy) + "px)"; }
  function onMove(e) { if (!drag || e.pointerId !== drag.id) return; e.preventDefault(); move(e.clientX, e.clientY); }
  function onUp(e) {
    if (!drag || e.pointerId !== drag.id) return;
    window.removeEventListener("pointermove", onMove); window.removeEventListener("pointerup", onUp); window.removeEventListener("pointercancel", onUp);
    var p = drag.p, br = board.getBoundingClientRect();
    var bx = (drag.x - drag.dx - br.left) / scale, by = (drag.y - drag.dy - br.top) / scale;
    var inBoard = drag.x >= br.left - 20 && drag.x <= br.right + 20 && drag.y >= br.top - 20 && drag.y <= br.bottom + 20;
    var wasTray = p.state === "tray";
    drag = null;
    if (Math.hypot(bx - p.bx, by - p.by) <= p.snap && e.type !== "pointercancel") lock(p, wasTray);
    else if (inBoard && e.type !== "pointercancel") {
      p.state = "loose";
      p.lx = Math.max(-p.bw * 0.3, Math.min(W - p.bw * 0.7, bx)); p.ly = Math.max(-p.bh * 0.3, Math.min(H - p.bh * 0.7, by));
      if (wasTray) trayOrder.splice(trayOrder.indexOf(p.id), 1);
      put(p); renderTray();
    } else {
      if (!wasTray) { p.state = "tray"; trayOrder.splice(Math.min(trayOrder.length, page * perPage), 0, p.id); }
      renderTray();
    }
  }
  function lock(p, wasTray) {
    if (wasTray) { var i = trayOrder.indexOf(p.id); if (i >= 0) trayOrder.splice(i, 1); }
    p.state = "locked"; put(p);
    p.el.classList.remove("snap"); void p.el.offsetWidth; p.el.classList.add("snap");
    renderTray(); progress(); save();
    if (pieces.every(function (q) { return q.state === "locked"; })) finish();
  }
  board.addEventListener("pointerdown", onDown);
  trayEl.addEventListener("pointerdown", onDown);
  document.addEventListener("dragstart", function (e) { if (e.target.closest && e.target.closest(".pc")) e.preventDefault(); });

  // ------------------------------------------------------------------ finishing
  function finish() {
    solved = true; stopTimer(); save(); renderTray();
    var t = Math.round(elapsed()), bk = "jigsaw-best:" + state.cut + ":" + state.size, best = store(bk);
    var isBest = !best || t < best; if (isBest) { best = t; store(bk, t); }
    $("done-p").textContent = "You finished " + (state.custom ? "your own" : state.pic === today ? "today's" : "the " + state.pic.name) + " " + state.size + "-piece jigsaw" + (isBest ? ", a new best!" : ".");
    $("done-time").textContent = fmt(t); $("done-best").textContent = fmt(best);
    $("share").textContent = "Share my time";
    setTimeout(function () { var dlg = $("done"); if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", ""); }, 650);
  }
  $("done").addEventListener("close", function () {
    // Hand over to the site's "play next" card and count the finish (account.js).
    window.dispatchEvent(new CustomEvent("bgw:finished", { detail: { game: "jigsaw" } }));
  });
  $("share").addEventListener("click", function () {
    var text = "I finished " + (state.pic === today && !state.custom ? "today's" : "a") + " BGameWorld Christmas Jigsaw (" + state.size + " pieces) in " + fmt(elapsed()) + ".";
    var url = "https://bgameworld.com/play/jigsaw/?ref=share", btn = this;
    function copy() {
      if (navigator.clipboard) navigator.clipboard.writeText(text + " " + url).then(function () { btn.textContent = "Copied!"; }, function () { btn.textContent = "Couldn't copy"; });
    }
    if (navigator.share) navigator.share({ title: "Christmas Jigsaw", text: text, url: url }).catch(function (e) { if (!e || e.name !== "AbortError") copy(); });
    else copy();
  });
  $("again").addEventListener("click", function () {
    var i = PICTURES.indexOf(state.pic), next = PICTURES[(i + 1) % PICTURES.length];
    $("done").close(); choose(next);
  });

  // ------------------------------------------------------------------ controls
  function syncControls() {
    [].forEach.call($("sizes").children, function (b) { b.setAttribute("aria-pressed", +b.dataset.size === state.size); });
    [].forEach.call($("cuts").children, function (b) { b.setAttribute("aria-pressed", b.dataset.cut === state.cut); });
    [].forEach.call($("pics").children, function (b) { b.setAttribute("aria-pressed", !state.custom && b.dataset.slug === state.pic.slug); });
    var d = now(), name = state.custom ? "Your photo" : state.pic.name;
    $("sub").textContent = state.custom ? "Your own photo" : state.pic === today
      ? d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }) + " · " + name : name;
    $("refname").textContent = name;
    $("credit").innerHTML = state.custom ? "" : PIX.credit(state.pic);
    $("reflabel").textContent = state.custom ? "YOUR PHOTO" : state.pic === today ? "TODAY'S PICTURE" : "THIS PICTURE";
    var rc = $("refpic").getContext("2d"); rc.drawImage(src, 0, 0, 240, 160);
    $("ownswitch").hidden = !state.custom; $("refnote").hidden = !!state.custom;
  }
  $("sizes").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b && +b.dataset.size !== state.size) { save(); state.size = +b.dataset.size; build(); } });
  $("cuts").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b && b.dataset.cut !== state.cut) { save(); state.cut = b.dataset.cut; build(); } });
  $("peek").addEventListener("click", function () { var on = !board.classList.contains("show"); board.classList.toggle("show", on); this.setAttribute("aria-pressed", on); this.lastChild.textContent = on ? "Hide picture" : "Show picture"; });
  $("prev").addEventListener("click", function () { if (page > 0) { page--; renderTray(); } });
  $("next").addEventListener("click", function () { page++; renderTray(); });
  $("restart").addEventListener("click", function () { var k = key(); if (k) try { localStorage.removeItem(k); } catch (e) {} build(); });
  $("hint").addEventListener("click", function () {
    if (solved) return;
    var p = pieces[trayOrder[page * perPage]] || pieces[trayOrder[0]] || pieces.filter(function (q) { return q.state === "loose"; })[0];
    if (!p) return;
    startTimer(); lock(p, p.state === "tray");
  });

  PICTURES.forEach(function (pic) {
    var b = document.createElement("button"); b.type = "button"; b.dataset.slug = pic.slug; b.setAttribute("aria-label", pic.name + (pic === today ? ", today's picture" : ""));
    b.innerHTML = '<img src="' + PIX.src(pic, 300, 200, 60) + '" alt="" width="300" height="200" loading="lazy">' + (pic === today ? '<span class="tag">Today</span>' : '<span class="tag kind">' + (pic.kind === "toon" ? "Cartoon" : "Real") + '</span>');
    b.addEventListener("click", function () { if (state.custom || pic !== state.pic) choose(pic); });
    $("pics").appendChild(b);
  });

  function loadImage(url) {
    return new Promise(function (ok, fail) { var im = new Image(); if (/^https:/.test(url)) im.crossOrigin = "anonymous"; im.onload = function () { ok(im); }; im.onerror = fail; im.src = url; });
  }
  function paint(im) { // cover-crop to 3:2
    var r = Math.max(W / im.width, H / im.height), w = im.width * r, h = im.height * r;
    srcCtx.fillStyle = "#000"; srcCtx.fillRect(0, 0, W, H);
    srcCtx.drawImage(im, (W - w) / 2, (H - h) / 2, w, h);
  }
  function choose(pic) {
    save();
    return loadImage(PIX.src(pic, 1500, 1000)).then(function (im) {
      state.pic = pic; state.custom = false; OWN.mark(false); paint(im); build();
      if (solved) setTimeout(function () { $("count").textContent = "All " + pieces.length + " placed. Solved in " + fmt(timer.acc); }, 0);
    });
  }
  // Your own photo: from the gallery, the camera, a drop or a paste (see BGW_OWN in /play/pictures.js).
  var OWN = window.BGW_OWN;
  function useOwn(data) {
    return loadImage(data).then(function (im) {
      save(); OWN.keep(data); OWN.mark(true);
      state.custom = OWN.id(data); paint(im); build(); window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  function useFile(f) {
    alertLine("Opening your photo…");
    OWN.fromFile(f).then(useOwn).catch(function () { alertLine("That file couldn't be opened as a picture. Try a JPG or PNG."); });
  }
  ["photo", "camera", "photo2"].forEach(function (id) {
    var inp = $(id); if (!inp) return;
    inp.addEventListener("change", function () { var f = this.files && this.files[0]; if (f) useFile(f); this.value = ""; });
  });
  OWN.listen(useFile);
  function alertLine(msg) { $("count").textContent = msg; }

  var rt = 0;
  if (window.ResizeObserver) new ResizeObserver(function () { clearTimeout(rt); rt = setTimeout(function () { layout(false); }, 100); }).observe(board);
  else window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(function () { layout(false); }, 100); });

  // Read-only hook for automated tests (positions in board units).
  window.__jigsaw = { pieces: function () { return pieces.map(function (p) { return { id: p.id, bx: p.bx, by: p.by, bw: p.bw, bh: p.bh, state: p.state }; }); }, scale: function () { return scale; } };

  if (OWN.wanted()) useOwn(OWN.get()).catch(function () { choose(today); }); else choose(today);
})();
