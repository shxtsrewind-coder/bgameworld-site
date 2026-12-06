// Fan pages: Facebook Pages about a celebrity that also show BGameWorld's puzzles (tools/social/fanpage.py).
//
// Each page is one entry in PAGES, with its own Page ID and never-expiring Page token as Cloudflare
// secrets. Schedule and captions: src/fanposts.json (puzzles and picture polls, image in social/fan/).
// Like the BGameWorld posts, a puzzle's link goes in the Page's first comment, never in the post
// (src/fblink.js). Polls have no link. Pause one page: KV key FANPAGE_PAUSED_<key> = 1.
import fanposts from "./fanposts.json";
import { splitLink, commentLink, restoreCaption } from "./fblink.js";

const GRAPH = "https://graph.facebook.com/v26.0";
const SITE = "https://bgameworld.com";
const WINDOW_MS = 6 * 60 * 60 * 1000;
const ERROR_TTL = 14 * 24 * 60 * 60;
export const PAGES = {
  mrbean: { name: "Mr. Bean fan page", id: "MRBEAN_PAGE_ID", token: "MRBEAN_PAGE_TOKEN" },
};
const creds = (env, key) => ({ id: env[PAGES[key].id], token: env[PAGES[key].token] });

export async function fanpageDue(env, now) {
  if ((await env.SOCIAL.get("PAUSED")) === "1") return;
  for (const p of fanposts) {
    const at = Date.parse(p.at);
    if (at > now || now - at > WINDOW_MS || !PAGES[p.page]) continue;
    const { id, token } = creds(env, p.page);
    if (!id || !token) continue;                                    // that page isn't connected yet
    if ((await env.SOCIAL.get(`FANPAGE_PAUSED_${p.page}`)) === "1") continue;
    const key = `fan:${p.id}`;
    if (await env.SOCIAL.get(key)) continue;
    await env.SOCIAL.put(key, "posting", { expirationTtl: 3600 });  // claim it so an overlapping run can't post twice
    try {
      const { caption, link } = splitLink(p.caption);
      const res = await fetch(`${GRAPH}/${id}/photos`, {
        method: "POST", body: new URLSearchParams({ url: `${SITE}/${p.image}`, message: caption, access_token: token }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && (data.post_id || data.id)) {
        const rec = { post_id: data.post_id || data.id, posted_at: new Date().toISOString() };
        await env.SOCIAL.put(key, JSON.stringify(rec));
        await env.SOCIAL.delete(`fanerr:${p.id}`);
        if (link) {
          Object.assign(rec, await commentLink(rec.post_id, link, token));
          if (rec.comment_error) Object.assign(rec, await restoreCaption(rec.post_id, p.caption, token));
          await env.SOCIAL.put(key, JSON.stringify(rec));
        }
      } else {
        await env.SOCIAL.delete(key);                                // the next run tries again, inside the window
        const e = data.error || {};
        await env.SOCIAL.put(`fanerr:${p.id}`, JSON.stringify({ at: new Date().toISOString(), status: res.status, message: e.message || "Unexpected response from Facebook", code: e.code, type: e.type }), { expirationTtl: ERROR_TTL });
      }
    } catch (err) {
      await env.SOCIAL.delete(key);
      await env.SOCIAL.put(`fanerr:${p.id}`, JSON.stringify({ at: new Date().toISOString(), message: String(err && err.message ? err.message : err) }), { expirationTtl: ERROR_TTL });
    }
  }
}

export async function fanpageStatus(env, now, span = 2 * 86400000) {
  const out = {};
  for (const [k, page] of Object.entries(PAGES)) {
    const { id, token } = creds(env, k);
    const list = fanposts.filter((p) => p.page === k);
    const o = { name: page.name, configured: Boolean(id && token), paused: (await env.SOCIAL.get(`FANPAGE_PAUSED_${k}`)) === "1",
      scheduled_until: list.length ? list[list.length - 1].at : null, posts: [] };
    for (const p of list) {
      if (Math.abs(Date.parse(p.at) - now) > span) continue;
      const done = await env.SOCIAL.get(`fan:${p.id}`), err = await env.SOCIAL.get(`fanerr:${p.id}`), at = Date.parse(p.at);
      const state = done && done !== "posting" ? "posted" : done === "posting" ? "posting" : at > now ? "scheduled" : now - at <= WINDOW_MS ? "due" : "missed";
      const row = { id: p.id, kind: p.kind, at: p.at, state };
      if (done && done !== "posting") row.facebook = JSON.parse(done);
      if (err) row.last_error = JSON.parse(err);
      o.posts.push(row);
    }
    out[k] = o;
  }
  return out;
}
