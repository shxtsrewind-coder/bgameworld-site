/* Word Ladder Solver (bgameworld.com/word-ladder-solver/).
   Finds the shortest ladder between two words of the same length (3 to 6 letters): one letter changes
   at a time and every step is a real word. Steps come from an everyday list first (words-N.json "core");
   if that can't join them, rarer words ("valid") are allowed and marked. Breadth-first search, so the
   first ladder found is a shortest one; it also counts how many shortest ladders there are.
   Lists are built by build_lists.py (kept outside the repo) from the same sources as Wordezy Ladder. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var ABC = "abcdefghijklmnopqrstuvwxyz";
  var lists = {};
  var shown = { all: [], at: 0 };

  function load(n) {
    if (!lists[n]) lists[n] = fetch("/word-ladder-solver/words-" + n + ".json").then(function (r) {
      if (!r.ok) throw new Error("list");
      return r.json();
    }).then(function (d) {
      var rank = new Map();
      d.core.forEach(function (w, i) { rank.set(w, i); });
      return { valid: new Set(d.valid), core: new Set(d.core), rank: rank };
    });
    return lists[n];
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function neighbours(w, ok) {
    var out = [];
    for (var i = 0; i < w.length; i++) for (var j = 0; j < 26; j++) {
      var c = ABC[j];
      if (c === w[i]) continue;
      var x = w.slice(0, i) + c + w.slice(i + 1);
      if (ok(x)) out.push(x);
    }
    return out;
  }
  // Every shortest route at once: distance, the words one step closer to the start, and how many routes
  function search(a, b, ok) {
    var dist = {}, preds = {}, count = {}, q = [a], h = 0;
    dist[a] = 0; preds[a] = []; count[a] = 1;
    while (h < q.length) {
      var w = q[h++];
      if (b in dist && dist[w] >= dist[b]) break;
      var nb = neighbours(w, ok);
      for (var k = 0; k < nb.length; k++) {
        var x = nb[k];
        if (!(x in dist)) { dist[x] = dist[w] + 1; preds[x] = [w]; count[x] = count[w]; q.push(x); }
        else if (dist[x] === dist[w] + 1) { preds[x].push(w); count[x] += count[w]; }
      }
    }
    return b in dist ? { moves: dist[b], preds: preds, count: count[b] } : null;
  }
  // Up to `limit` shortest ladders, the one with the most familiar words first
  function routes(res, a, b, limit, rank) {
    var out = [], r = function (w) { return rank.has(w) ? rank.get(w) : 1e6; };
    (function walk(w, tail) {
      if (out.length >= limit) return;
      if (w === a) { out.push([a].concat(tail)); return; }
      var ps = res.preds[w].slice().sort(function (x, y) { return r(x) - r(y) || (x < y ? -1 : 1); });
      for (var i = 0; i < ps.length && out.length < limit; i++) walk(ps[i], [w].concat(tail));
    })(b, []);
    return out;
  }

  function say(html, kind) {
    var o = $("out");
    o.className = "out" + (kind ? " " + kind : "");
    o.innerHTML = html;
  }
  function ladderHTML(path, core) {
    return '<ol class="ladder">' + path.map(function (w, i) {
      var prev = i ? path[i - 1] : null, rare = i && i < path.length - 1 && !core.has(w);
      var letters = w.split("").map(function (ch, j) {
        return '<span class="t' + (prev && prev[j] !== ch ? " ch" : "") + '">' + esc(ch) + "</span>";
      }).join("");
      return '<li' + (rare ? ' class="rare" title="A rarer word"' : "") + '><span class="n">' + (i === 0 ? "Start" : i === path.length - 1 ? "End" : i) +
        '</span><span class="w" aria-label="' + esc(w) + '">' + letters + "</span>" + (rare ? '<span class="tag">rarer word</span>' : "") + "</li>";
    }).join("") + "</ol>";
  }
  function show() {
    var r = shown, path = r.all[r.at];
    var many = r.count > 1;
    var cnt = r.count > 999 ? "more than 1,000" : r.count.toLocaleString("en-US");
    say('<p class="res"><b>' + esc(r.a.toUpperCase()) + " to " + esc(r.b.toUpperCase()) + ": " + r.moves + (r.moves === 1 ? " move" : " moves") + "</b>" +
      (many ? " &middot; ladder " + (r.at + 1) + " of " + cnt + " shortest" : " &middot; the only shortest ladder") + "</p>" +
      (r.rare ? '<p class="note">These two can only be joined through rarer words, marked below.</p>' : "") +
      ladderHTML(path, r.core) +
      '<div class="acts">' + (many && r.all.length > 1 ? '<button type="button" class="btn ghost" id="next">Show another ladder</button>' : "") +
      '<button type="button" class="btn ghost" id="copy">Copy the ladder</button>' +
      '<a class="btn" href="/play/wordezy-ladder/?ref=solver">Play today&rsquo;s Word Ladder</a></div>', "ok");
    var nx = $("next");
    if (nx) nx.onclick = function () { shown.at = (shown.at + 1) % shown.all.length; show(); };
    $("copy").onclick = function () {
      var text = path.map(function (w) { return w.toUpperCase(); }).join(" > ") + " (" + r.moves + " moves) via bgameworld.com/word-ladder-solver/";
      var b = $("copy");
      (navigator.clipboard ? navigator.clipboard.writeText(text) : Promise.reject()).then(function () { b.textContent = "Copied"; }, function () { window.prompt("Copy the ladder:", text); });
    };
  }

  function solve(from, to, push) {
    var a = String(from || "").trim().toLowerCase(), b = String(to || "").trim().toLowerCase();
    if (!a || !b) return say("Type a word in both boxes.", "bad");
    if (!/^[a-z]+$/.test(a) || !/^[a-z]+$/.test(b)) return say("Letters only, please: no spaces, numbers or hyphens.", "bad");
    if (a.length !== b.length) return say("Both words need the same number of letters. " + a.toUpperCase() + " has " + a.length + " and " + b.toUpperCase() + " has " + b.length + ".", "bad");
    if (a.length < 3 || a.length > 6) return say("The solver works with words of 3 to 6 letters.", "bad");
    if (push) {
      var u = new URL(location.href);
      u.searchParams.set("from", a); u.searchParams.set("to", b);
      history.replaceState(null, "", u.pathname + u.search);
    }
    if (a === b) return say("That&rsquo;s the same word twice: no moves needed!", "bad");
    say('<p class="res">Searching&hellip;</p>');
    load(a.length).then(function (L) {
      var unknown = [a, b].filter(function (w) { return !L.valid.has(w); });
      if (unknown.length) return say("We don&rsquo;t know " + unknown.map(function (w) { return "<b>" + esc(w.toUpperCase()) + "</b>"; }).join(" or ") +
        ". Check the spelling, or try another everyday word.", "bad");
      var res = search(a, b, function (x) { return L.core.has(x) || x === b; }), rare = false;
      if (!res) { res = search(a, b, function (x) { return L.valid.has(x); }); rare = true; }
      if (!res) {
        var lonely = [a, b].filter(function (w) { return !neighbours(w, function (x) { return L.valid.has(x); }).length; });
        return say("<p class='res'><b>No ladder between " + esc(a.toUpperCase()) + " and " + esc(b.toUpperCase()) + ".</b></p><p>" +
          (lonely.length ? lonely.map(function (w) { return esc(w.toUpperCase()); }).join(" and ") + (lonely.length > 1 ? " have" : " has") +
            " no neighbours: no real word is one letter away" + (lonely.length > 1 ? " from either" : "") + ", so a ladder can&rsquo;t start or finish there."
            : "They sit in separate parts of the word web: no chain of real words joins them.") +
          (a.length >= 5 ? " Longer words have far fewer neighbours, so this happens a lot with " + a.length + "-letter words." : "") + "</p>", "bad");
      }
      shown = { a: a, b: b, moves: res.moves, count: res.count, all: routes(res, a, b, 6, L.rank), at: 0, rare: rare, core: L.core };
      show();
    }).catch(function () { say("Couldn&rsquo;t load the word list. Check your connection and try again.", "bad"); });
  }

  $("solver").addEventListener("submit", function (e) { e.preventDefault(); solve($("from").value, $("to").value, true); });
  $("swap").onclick = function () { var f = $("from"), t = $("to"), x = f.value; f.value = t.value; t.value = x; };
  document.querySelectorAll("[data-pair]").forEach(function (el) {
    el.addEventListener("click", function () {
      var p = el.getAttribute("data-pair").split(" ");
      $("from").value = p[0].toUpperCase(); $("to").value = p[1].toUpperCase();
      solve(p[0], p[1], true);
      $("solver").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
  var q = new URLSearchParams(location.search);
  if (q.get("from") && q.get("to")) { $("from").value = q.get("from").toUpperCase(); $("to").value = q.get("to").toUpperCase(); solve(q.get("from"), q.get("to"), false); }
})();
