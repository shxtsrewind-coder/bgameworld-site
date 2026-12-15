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
  return service.fetch(request);
}
