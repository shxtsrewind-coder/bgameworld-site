// The games live at bgameworld.com/play/<game>/.
//
// Each game is still its own Worker, deployed from its own repo. This site's
// Worker hands every /play/<game>/... request to that game's Worker through a
// service binding (wrangler.jsonc, "services"), path unchanged; the game's
// Worker serves its files from there. The games' old addresses
// (wordezy.bgameworld.com and so on) redirect here (see worker.js in each game).
export const PLAY = {
  "wordezy": { binding: "GAME_WORDEZY", oldHost: "wordezy.bgameworld.com" },
  "wordezy-search": { binding: "GAME_WORDEZY_SEARCH", oldHost: "wordezysearch.bgameworld.com" },
  "wordezy-scramble": { binding: "GAME_WORDEZY_SCRAMBLE", oldHost: "wordezyscramble.bgameworld.com" },
  "wordezy-ladder": { binding: "GAME_WORDEZY_LADDER", oldHost: "wordezyladder.bgameworld.com" },
  "warmezy": { binding: "GAME_WARMEZY", oldHost: "warmezy.bgameworld.com" },
  "letterezy": { binding: "GAME_LETTEREZY", oldHost: "letterezy.bgameworld.com" },
  "lingoezy": { binding: "GAME_LINGOEZY", oldHost: "lingoezy.bgameworld.com" },
  "sortezy": { binding: "GAME_SORTEZY", oldHost: "sortezy.bgameworld.com" },
  "linkezy": { binding: "GAME_LINKEZY", oldHost: "linkezy.bgameworld.com" },
  "mergezy": { binding: "GAME_MERGEZY", oldHost: "mergezy.bgameworld.com" },
  "when-and-where": { binding: "GAME_WHEN_AND_WHERE", oldHost: "whenandwhere.bgameworld.com" },
};

/** The response for /play/..., or null when the path isn't a game's. */
export function playRoute(request, env, url) {
  const m = url.pathname.match(/^\/play\/([a-z-]+)(\/.*)?$/);
  if (!m) {
    if (url.pathname === "/play" || url.pathname === "/play/") return Response.redirect(url.origin + "/games/", 302);
    return null;
  }
  const game = PLAY[m[1]];
  if (!game) return null; // unknown game: the normal 404
  if (!m[2]) return Response.redirect(url.origin + "/play/" + m[1] + "/" + url.search, 301);
  const service = env[game.binding];
  if (!service) return new Response("This game is not connected yet.", { status: 503 });
  // A friend's challenge link (?c=K7P2Q): the preview in WhatsApp, iMessage and the like names the challenge.
  if (m[1] === "wordezy-ladder" && m[2] === "/" && CODE_RE.test(url.searchParams.get("c") || ""))
    return challengePreview(request, service, url).catch(() => service.fetch(request));
  return service.fetch(request);
}

const SB_URL = "https://hkcvtoozpeybwehqtiif.supabase.co";
const SB_KEY = "sb_publishable_CGTFNipWN_1IeG28m4upSg_n2HSsGai"; // public, read-only use here
const CODE_RE = /^[A-Za-z0-9]{5}$/;

async function fetchChallenge(code) {
  try {
    const ask = fetch(`${SB_URL}/rest/v1/rpc/ladder_challenge_get`, {
      method: "POST",
      headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}`, "content-type": "application/json" },
      body: JSON.stringify({ p_code: code }),
    }).then((r) => (r.ok ? r.json() : null));
    // Never hold the page up for the preview: give up after a second and a half.
    const d = await Promise.race([ask, new Promise((ok) => setTimeout(() => ok(null), 1500))]);
    return d && d.code ? d : null;
  } catch {
    return null;
  }
}

async function challengePreview(request, service, url) {
  const code = url.searchParams.get("c").toUpperCase();
  const [res, ch] = await Promise.all([service.fetch(request), fetchChallenge(code)]);
  if (!ch || !(res.headers.get("content-type") || "").includes("text/html")) return res;
  const up = (w) => String(w).toUpperCase();
  const title = `${ch.name} challenged you: ${up(ch.start)} → ${up(ch.target)} in ${ch.moves} moves`;
  const desc = `Can you beat ${ch.name}? Climb from ${up(ch.start)} to ${up(ch.target)}, changing one letter at a time. A free word ladder on BGameWorld.`;
  const content = (v) => ({ element: (e) => e.setAttribute("content", v) });
  return new HTMLRewriter()
    .on("title", { element: (e) => e.setInnerContent(`${title} | Wordezy Ladder`) })
    .on('meta[property="og:title"]', content(title))
    .on('meta[name="twitter:title"]', content(title))
    .on('meta[name="description"]', content(desc))
    .on('meta[property="og:description"]', content(desc))
    .on('meta[name="twitter:description"]', content(desc))
    .on('meta[property="og:url"]', content(`https://bgameworld.com/play/wordezy-ladder/?c=${code}`))
    .transform(res);
}
