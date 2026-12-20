/* BGameWorld Christmas pictures from Unsplash, shared by the Jigsaw and the Slider.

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
  window.BGW_PICTURES = { list: P, src: src, credit: credit, today: today };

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
  function wanted() { return /[?&]own=1\b/.test(location.search) && !!get(); }
  function mark(on) { // keep ?own=1 in the address so a reload reopens your photo
    try {
      var u = new URL(location.href);
      if (on) u.searchParams.set("own", "1"); else u.searchParams.delete("own");
      history.replaceState(history.state, "", u.pathname + u.search + u.hash);
    } catch (e) {}
  }
  // Drop a picture anywhere on the page, or paste one, to use it.
  function listen(use) {
    var over = 0;
    document.addEventListener("dragenter", function (e) { if (hasFile(e)) { over++; document.body.classList.add("dropping"); } });
    document.addEventListener("dragleave", function () { if (over && --over === 0) document.body.classList.remove("dropping"); });
    document.addEventListener("dragover", function (e) { if (hasFile(e)) e.preventDefault(); });
    document.addEventListener("drop", function (e) {
      over = 0; document.body.classList.remove("dropping");
      var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) { e.preventDefault(); use(f); }
    });
    document.addEventListener("paste", function (e) {
      var items = (e.clipboardData && e.clipboardData.items) || [];
      for (var i = 0; i < items.length; i++) if (items[i].kind === "file" && /^image\//.test(items[i].type)) { use(items[i].getAsFile()); e.preventDefault(); return; }
    });
    function hasFile(e) { return e.dataTransfer && [].indexOf.call(e.dataTransfer.types || [], "Files") >= 0; }
  }
  window.BGW_OWN = { fromFile: fromFile, keep: keep, get: get, wanted: wanted, mark: mark, listen: listen, id: hash };
})();
