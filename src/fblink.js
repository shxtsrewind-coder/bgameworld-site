// Links on Facebook go in the Page's first comment, not in the post.
//
// Facebook shows posts that carry an outside link to far fewer people, and Pages that don't pay
// may share only a couple of link posts a month (Meta's 2026 limit). So the post says
// "link in the comments 👇" and the Page comments the link straight after posting. On Reels this
// also makes the link tappable for the first time (links in a Reel's description aren't).
//
// No link ever goes in a caption. Commenting as the Page needs the pages_manage_engagement
// permission on FB_PAGE_TOKEN; while Facebook refuses, posts simply go out without a link, and
// captions say "…free on BGameWorld" instead of pointing to a comment that isn't there (KV key
// fb:comments = "denied", cleared by the next comment that goes through). The refusal shows on
// /api/social/status and the admin page.
const GRAPH = "https://graph.facebook.com/v26.0";
const LINK = /https:\/\/\S+/;

// "…\n\nPlay today's Wordezy free: https://…\n\n#hashtags"
//   -> caption "…\n\nPlay today's Wordezy free: link in the comments 👇\n\n#hashtags"
//      link    "Play today's Wordezy free: https://…"
// pointer null: no comment will carry the link, so the line ends "… on BGameWorld" instead.
export function splitLink(text, pointer = "link in the comments 👇") {
  const keep = [], links = [];
  for (const line of String(text).split("\n")) {
    if (!LINK.test(line)) { keep.push(line); continue; }
    // "Comment your answer 👇 Then play…" reads as engagement bait, which Facebook also shows to fewer people.
    const clean = line.replace(/^\s*Comment your answer\s*👇?\s*Then\s+/i, "").trim();
    const lead = clean.replace(LINK, "").replace(/[\s:–-]+$/, "").trim();
    const say = lead ? lead.charAt(0).toUpperCase() + lead.slice(1) : "Play free";
    if (!links.length) keep.push(pointer ? `${say}: ${pointer}` : `${say} on BGameWorld`);   // one line, however many links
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

// The caption pointer for the next post: "link in the comments 👇", or null while the Page can't comment.
export async function fbPointer(env) {
  return (await env.SOCIAL.get("fb:comments")) === "denied" ? null : undefined;
}

// Remembers whether the Page may comment: a permission refusal (codes 10, 200-299) turns the pointer off,
// any comment that goes through turns it back on.
export async function noteComment(env, rec) {
  if (rec.comment_id) await env.SOCIAL.delete("fb:comments");
  else if (rec.comment_error && (rec.comment_error.code === 10 || (rec.comment_error.code >= 200 && rec.comment_error.code < 300)))
    await env.SOCIAL.put("fb:comments", "denied");
}
