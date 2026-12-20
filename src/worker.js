// BGameWorld site Worker.
//
// The site itself is still plain static files (served straight from assets).
// This Worker adds two things:
//   1. Every 30 minutes (cron), it posts any Facebook puzzle from posts.json
//      whose time has come, using the Page ID and Page token stored as
//      Cloudflare secrets (FB_PAGE_ID, FB_PAGE_TOKEN).
//   2. GET /api/social/status shows what has been posted, what is scheduled
//      and any errors. It never shows the token.
//
//   3. TikTok drafts (src/tiktok.js): at each TikTok puzzle's time it sends the
//      slideshow to the connected account's TikTok inbox, ready to post.
//   4. Pinterest RSS feeds at /feed/pins/<board>.xml (src/pins.js) that
//      Pinterest's auto-publish turns into Pins, a few a day.
//   5. Facebook Reels (src/reels.js): gameplay videos from /social/reels/,
//      posted to the Page on the schedule in src/reels.json.
//   6. Pinterest video Pins (src/pinterest.js): one gameplay video a day via
//      the Pinterest API, once the app is connected.
//   7. YouTube Shorts (src/youtube.js): puzzle and gameplay Shorts from
//      src/shorts.json, uploaded at their times once the channel is connected.
//   8. Instagram (src/instagram.js): puzzle carousels (puzzle, then answer) and
//      puzzle Reels from src/instagram.json, once INSTAGRAM_TOKEN is set.
//   9. Fan pages (src/fanpage.js): celebrity fan Pages (Mr. Bean first) with themed puzzles and polls
//      from src/fanposts.json, once that Page's ID and token are set (MRBEAN_PAGE_ID, MRBEAN_PAGE_TOKEN).
//  10. The daily puzzle email (src/dailymail.js): from 11:00 UTC, to members who asked for it, through
//      Resend (RESEND_API_KEY, SUPABASE_SERVICE_KEY). /unsubscribe and /api/mail/preview live there too.
//  11. /go/pinterest: redirects to the BGameWorld Pinterest profile (for "Follow on Pinterest" buttons).
//  12. /play/<game>/: the games, each served by its own Worker (src/play.js).
//
// To pause posting: in the SOCIAL KV namespace, set the key PAUSED to 1.
// Delete the key (or set it to 0) to resume.
import posts from "./posts.json";
import { tiktokRoute, tiktokDue, tiktokStatus } from "./tiktok.js";
import { pinFeed } from "./pins.js";
import { reelsDue, reelsStatus } from "./reels.js";
import { pinterestRoute, pinterestDue, pinterestStatus, pinterestProfileUrl } from "./pinterest.js";
import { youtubeRoute, youtubeDue, youtubeStatus } from "./youtube.js";
import { instagramDue, instagramStatus } from "./instagram.js";
import { printablesRoute, PRINTABLES_HOST } from "./printables.js";
import { splitLink, commentLink, fbPointer, noteComment } from "./fblink.js";
import { fanpageDue, fanpageStatus } from "./fanpage.js";
import { mailDue, mailStatus, mailRoute } from "./dailymail.js";
import { playRoute } from "./play.js";
import { shopRoute } from "./shop.js";

const GRAPH = "https://graph.facebook.com/v26.0";
const SITE = "https://bgameworld.com";
// A post is only sent within 6 hours of its time, so a long outage never
// dumps a backlog of old puzzles onto the Page at once.
// Adds ?ref=<tag> to bgameworld.com links in a post, so the admin page can tell
// which platform a visitor came from (in-app browsers often send no referrer).
export function tagLinks(text, tag) {
  // Links that already carry a tag (?utm_source=...) are left alone.
  return String(text).replace(/https:\/\/([a-z0-9-]+\.)?bgameworld\.com[^\s]*/g, (u) => (u.includes("?") ? u : `${u}?ref=${tag}`));
}

const WINDOW_MS = 6 * 60 * 60 * 1000;
const ERROR_TTL = 14 * 24 * 60 * 60;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === PRINTABLES_HOST || url.pathname === "/printables" || url.pathname.startsWith("/printables/")) return printablesRoute(request, env, url);
    if (url.pathname.startsWith("/play")) { const r = playRoute(request, env, url); if (r) return r; }
    if (url.pathname.startsWith("/api/shop/")) return shopRoute(request, env, url);
    if (url.pathname === "/api/social/status") return status(env, url);
    if (url.pathname === "/unsubscribe" || url.pathname === "/api/mail/preview") return mailRoute(request, env, url);
    if (url.pathname === "/go/pinterest") {
      const to = (await pinterestProfileUrl(env, Date.now()).catch(() => null)) || "https://www.pinterest.com/search/users/?q=BGameWorld";
      return Response.redirect(to, 302);
    }
    if (url.pathname.startsWith("/api/tiktok/")) return tiktokRoute(request, env, url);
    if (url.pathname.startsWith("/api/pinterest/")) return pinterestRoute(request, env, url);
    if (url.pathname.startsWith("/api/youtube/")) return youtubeRoute(request, env, url);
    if (url.pathname.startsWith("/feed/pins/")) {
      const feed = pinFeed(url, Date.now());
      if (feed) return feed;
    }
    return env.ASSETS.fetch(request);
  },

  async scheduled(event, env, ctx) {
    const now = Date.now();
    ctx.waitUntil(Promise.all([postDue(env, now), tiktokDue(env, now), reelsDue(env, now), pinterestDue(env, now), youtubeDue(env, now), instagramDue(env, now), fanpageDue(env, now), mailDue(env, now)]));
  },
};

async function postDue(env, now) {
  if (!env.FB_PAGE_ID || !env.FB_PAGE_TOKEN) return;
  if ((await env.SOCIAL.get("PAUSED")) === "1") return;

  for (const p of posts) {
    const at = Date.parse(p.at);
    if (at > now || now - at > WINDOW_MS) continue;

    const key = `fb:${p.id}`;
    if (await env.SOCIAL.get(key)) continue;
    // Claim it first so an overlapping run can't post it twice.
    await env.SOCIAL.put(key, "posting", { expirationTtl: 3600 });

    try {
      // The link goes in the Page's first comment, not the caption (src/fblink.js says why).
      const full = tagLinks(p.caption, "fb");
      const { caption, link } = splitLink(full, await fbPointer(env));     // no link ever goes in the caption
      const body = new URLSearchParams({
        url: `${SITE}/social/fb/${p.id}.png`,
        message: caption,
        access_token: env.FB_PAGE_TOKEN,
      });
      const res = await fetch(`${GRAPH}/${env.FB_PAGE_ID}/photos`, { method: "POST", body });
      const data = await res.json().catch(() => ({}));

      if (res.ok && (data.post_id || data.id)) {
        const postId = data.post_id || data.id;
        const rec = { post_id: postId, posted_at: new Date().toISOString() };
        await env.SOCIAL.put(key, JSON.stringify(rec));
        await env.SOCIAL.delete(`err:${p.id}`);
        if (link) {
          Object.assign(rec, await commentLink(postId, link, env.FB_PAGE_TOKEN));
          await noteComment(env, rec);              // if Facebook refused, this post has no link (never back in the caption)
          await env.SOCIAL.put(key, JSON.stringify(rec));
        }
      } else {
        // Release the claim so the next run retries (inside the 6-hour window).
        await env.SOCIAL.delete(key);
        const e = data.error || {};
        await env.SOCIAL.put(`err:${p.id}`, JSON.stringify({
          at: new Date().toISOString(),
          status: res.status,
          message: e.message || "Unexpected response from Facebook",
          code: e.code,
          type: e.type,
        }), { expirationTtl: ERROR_TTL });
      }
    } catch (err) {
      await env.SOCIAL.delete(key);
      await env.SOCIAL.put(`err:${p.id}`, JSON.stringify({
        at: new Date().toISOString(),
        message: String(err && err.message ? err.message : err),
      }), { expirationTtl: ERROR_TTL });
    }
  }
}

// The page lists what's around now: 2 days either side (?days= up to 5). Each item's state is its own
// KV read, and Cloudflare allows 1,000 reads per request, so listing every post ever made breaks the page.
async function status(env, url) {
  const now = Date.now();
  const days = Math.min(5, Math.max(1, Number(url.searchParams.get("days")) || 2));
  const span = days * 86400000;
  const out = {
    facebook_configured: Boolean(env.FB_PAGE_ID && env.FB_PAGE_TOKEN),
    paused: (await env.SOCIAL.get("PAUSED")) === "1",
    now: new Date(now).toISOString(),
    showing: `${days} day${days > 1 ? "s" : ""} either side of now${days < 5 ? " (add ?days=5 to see more)" : ""}`,
    posts_scheduled_until: posts.length ? posts[posts.length - 1].at : null,
    posts: [],
  };
  for (const p of posts) {
    if (Math.abs(Date.parse(p.at) - now) > span) continue;
    const done = await env.SOCIAL.get(`fb:${p.id}`);
    const err = await env.SOCIAL.get(`err:${p.id}`);
    const at = Date.parse(p.at);
    let state;
    if (done && done !== "posting") state = "posted";
    else if (done === "posting") state = "posting";
    else if (at > now) state = "scheduled";
    else if (now - at <= WINDOW_MS) state = "due";
    else state = "missed";
    const row = { id: p.id, game: p.game, at: p.at, state };
    if (done && done !== "posting") row.facebook = JSON.parse(done);
    if (err) row.last_error = JSON.parse(err);
    out.posts.push(row);
  }
  out.reels = await reelsStatus(env, now, span);
  out.pinterest = await pinterestStatus(env);
  out.tiktok = await tiktokStatus(env, now);
  out.youtube = await youtubeStatus(env, now, span);
  out.instagram = await instagramStatus(env, now, span);
  out.fanpages = await fanpageStatus(env, now, span);
  out.mail = await mailStatus(env, now);
  return new Response(JSON.stringify(out, null, 2), {
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}
