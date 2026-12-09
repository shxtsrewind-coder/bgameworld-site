// printables.bgameworld.com: free printable puzzle sheets (made by tools/social/printables.py, files in /printables/)
// and the RSS feeds the second Pinterest account auto-publishes from.
//
// It's a subdomain because Pinterest lets only one account claim a website, and only auto-publishes feed
// items that link to the account's own claimed site; the first account has claimed bgameworld.com.
//   printables.bgameworld.com/<path>          -> /printables/<path>, else the shared file (/fonts, /visit.js, /logo.webp)
//   printables.bgameworld.com/feed/<board>.xml -> Pins from src/printpins.json whose time has come
//     (not in use: Pinterest only reads feeds from a claimed site, so these Pins go up by CSV bulk upload,
//      tools/social/printables.py bulk_csv(); don't connect the feed as well, or every Pin posts twice)
//   bgameworld.com/printables/<path>          -> 301 to the subdomain, so there's one address per page
import pins from "./printpins.json";

export const PRINTABLES_HOST = "printables.bgameworld.com";
const HOST = `https://${PRINTABLES_HOST}`;
const BOARDS = {
  "word-searches": ["Printable Word Searches", "Free printable word search puzzles with answer keys from BGameWorld."],
  "word-puzzles": ["Printable Word Puzzles", "Free printable word scrambles and word ladders with answer keys from BGameWorld."],
  kids: ["Printable Puzzles for Kids", "Free printable word searches and word scrambles for kids from BGameWorld."],
  all: ["Free Printable Puzzles", "Free printable word puzzles with answer keys from BGameWorld."],
};

export async function printablesRoute(request, env, url) {
  if (url.hostname !== PRINTABLES_HOST) {
    return Response.redirect(`${HOST}${url.pathname.replace(/^\/printables/, "") || "/"}${url.search}`, 301);
  }
  const feed = url.pathname.match(/^\/feed\/([a-z-]+)\.xml$/);
  if (feed) return rss(feed[1], Date.now());
  // Pinterest's claim file (printables/pinterest-<code>.html) must answer at exactly this address. Cloudflare
  // would redirect "x.html" to "x", which Pinterest's check doesn't follow, so serve it here without one.
  const claim = url.pathname.match(/^\/(pinterest-[a-z0-9]+)\.html$/);
  if (claim) {
    const file = await env.ASSETS.fetch(new Request(new URL(`/printables/${claim[1]}`, url), request));
    if (file.ok) return new Response(file.body, { status: 200, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
  }
  const own = await env.ASSETS.fetch(new Request(new URL(`/printables${url.pathname}${url.search}`, url), request));
  if (own.status === 404) return env.ASSETS.fetch(request);           // shared files: fonts, logo, visit.js, favicon
  const loc = own.headers.get("location");
  if (loc && loc.startsWith("/printables/")) {                        // keep trailing-slash redirects on the short address
    const h = new Headers(own.headers); h.set("location", loc.slice("/printables".length));
    return new Response(own.body, { status: own.status, headers: h });
  }
  return own;
}

function rss(board, now) {
  if (!BOARDS[board]) return new Response("Not found", { status: 404 });
  const [name, about] = BOARDS[board];
  const items = pins
    .filter((p) => (board === "all" || p.board === board) && Date.parse(p.at) <= now)
    .sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
  const x = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const body = items.map((p) => `
  <item>
    <title>${x(p.title)}</title>
    <link>${x(p.link)}</link>
    <description>${x(p.description)}</description>
    <guid isPermaLink="false">bgameworld-printable-${p.id}</guid>
    <pubDate>${new Date(p.at).toUTCString()}</pubDate>
    <enclosure url="${x(p.image)}" type="image/jpeg" length="${p.bytes}"/>
    <media:content url="${x(p.image)}" medium="image" type="image/jpeg" width="1000" height="1500"/>
  </item>`).join("");
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
<channel>
  <title>BGameWorld: ${x(name)}</title>
  <link>${HOST}/</link>
  <description>${x(about)}</description>
  <language>en</language>
  <lastBuildDate>${new Date(items.length ? items[0].at : now).toUTCString()}</lastBuildDate>${body}
</channel>
</rss>
`;
  return new Response(xml, { headers: { "content-type": "application/rss+xml; charset=utf-8", "cache-control": "public, max-age=900", "x-robots-tag": "noindex" } });
}
