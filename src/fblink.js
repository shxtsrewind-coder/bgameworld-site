// Links on Facebook go in the Page's first comment, not in the post.
//
// Facebook shows posts that carry an outside link to far fewer people, and Pages that don't pay
// may share only a couple of link posts a month (Meta's 2026 limit). So the post says
// "link in the comments 👇" and the Page comments the link straight after posting. On Reels this
// also makes the link tappable for the first time (links in a Reel's description aren't).
//
// Commenting as the Page needs the pages_manage_engagement permission on FB_PAGE_TOKEN. If
// Facebook refuses, photo posts put the link back in the caption (as before), so no post
// is ever left without a way to the game, and the error shows on /api/social/status.
const GRAPH = "https://graph.facebook.com/v26.0";
const LINK = /https:\/\/\S+/;

// "…\n\nPlay today's Wordezy free: https://…\n\n#hashtags"
//   -> caption "…\n\nPlay today's Wordezy free: link in the comments 👇\n\n#hashtags"
//      link    "Play today's Wordezy free: https://…"
export function splitLink(text) {
  const keep = [], links = [];
  for (const line of String(text).split("\n")) {
    if (!LINK.test(line)) { keep.push(line); continue; }
    // "Comment your answer 👇 Then play…" reads as engagement bait, which Facebook also shows to fewer people.
    const clean = line.replace(/^\s*Comment your answer\s*👇?\s*Then\s+/i, "").trim();
    const lead = clean.replace(LINK, "").replace(/[\s:–-]+$/, "").trim();
    const say = lead ? lead.charAt(0).toUpperCase() + lead.slice(1) : "Play free";
    if (!links.length) keep.push(`${say}: link in the comments 👇`);   // one pointer, however many links
    links.push(`${say}: ${clean.match(LINK)[0]}`);
  }
  return { caption: keep.join("\n"), link: links.join("\n") };
}

async function call(path, fields) {
  const res = await fetch(`${GRAPH}/${path}`, { method: "POST", body: new URLSearchParams(fields) });
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok && !data.error, status: res.status, data };
}

export function errorOf(r) {
  const e = (r.data && r.data.error) || {};
  return { status: r.status, message: e.message || "Unexpected response from Facebook", code: e.code, type: e.type };
}

// The Page comments the link on its own post or Reel. Returns { comment_id } or { comment_error }.
export async function commentLink(objectId, link, token) {
  const r = await call(`${objectId}/comments`, { message: link, access_token: token });
  return r.ok && r.data.id ? { comment_id: r.data.id } : { comment_error: errorOf(r) };
}

// If commenting failed: put the full caption, link included, back on the photo post.
export async function restoreCaption(postId, caption, token) {
  const r = await call(postId, { message: caption, access_token: token });
  return r.ok ? { link_in_caption: true } : { restore_error: errorOf(r) };
}
