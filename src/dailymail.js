// The daily puzzle email: one short email a day to members who asked for it (account.js, /me/).
//
// Every day from 11:00 UTC the cron sends it through Resend to everyone in bgw_mail_subs who hasn't had
// today's yet: today's Wordezy Ladder (start and target, from src/dailyladders.json), today's Daily
// Challenge, and yesterday's ladder answer. Each email has a one-click unsubscribe link (/unsubscribe),
// also in the List-Unsubscribe headers that Gmail and Yahoo show as an "Unsubscribe" button.
//
// Secrets (Cloudflare dashboard, type Secret):
//   RESEND_API_KEY        a Resend API key with sending access for mail.bgameworld.com
//   SUPABASE_SERVICE_KEY  the Supabase project's secret (service_role) key: lets the Worker read who to email
// Optional vars: MAIL_DAILY_CAP (default 80, under Resend's free 100 a day, which sign-in codes share),
//   MAIL_HOUR_UTC (default 11), MAIL_POSTAL_ADDRESS (shown in the footer if set).
// Pause: KV key MAIL_PAUSED = 1 (or PAUSED for everything). Preview: /api/mail/preview (?date=YYYY-MM-DD).
// More ladders: tools/mail/ladders.ts rewrites src/dailyladders.json (the admin page warns 30 days ahead).
import ladders from "./dailyladders.json";

const SITE = "https://bgameworld.com";
const SB_URL = "https://hkcvtoozpeybwehqtiif.supabase.co";
const SB_PUBLIC = "sb_publishable_CGTFNipWN_1IeG28m4upSg_n2HSsGai"; // the public key, as in account.js
const FROM = "BGameWorld <play@mail.bgameworld.com>";
const REPLY_TO = "bgameworld01@gmail.com";
const BATCH = 100;           // Resend's most per batch call
const RUNS = 5;              // batches per cron run
const hourUtc = (env) => Number(env.MAIL_HOUR_UTC) || 11;
const dailyCap = (env) => Number(env.MAIL_DAILY_CAP) || 80;

const GAMES = {
  wordezy: ["Wordezy", "https://bgameworld.com/play/wordezy/", "Guess today's 5-letter word in 6 tries"],
  wordsearch: ["Wordezy Search", "https://bgameworld.com/play/wordezy-search/", "Find every hidden word on today's board"],
  scramble: ["Wordezy Scramble", "https://bgameworld.com/play/wordezy-scramble/", "Unscramble five words against the clock"],
  ladder: ["Wordezy Ladder", "https://bgameworld.com/play/wordezy-ladder/", "Turn one word into another, a letter at a time"],
  warmezy: ["Warmezy", "https://bgameworld.com/play/warmezy/", "Find the secret word by how close each guess is"],
  letterezy: ["Letterezy", "https://bgameworld.com/play/letterezy/", "Spell big words from a bag of letters"],
  lingoezy: ["Lingoezy", "https://bgameworld.com/play/lingoezy/", "Spot the right translation, dodge the traps"],
  sortezy: ["Sortezy", "https://bgameworld.com/play/sortezy/", "Pour the colours until every tube matches"],
  linkezy: ["Linkezy", "https://bgameworld.com/play/linkezy/", "Join the dots without crossing a line"],
  mergezy: ["Mergezy", "https://bgameworld.com/play/mergezy/", "Merge three of a kind to climb higher"],
  timeguess: ["When & Where", "https://bgameworld.com/play/when-and-where/", "Guess when and where a real photo was taken"],
};

const e = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const dayOf = (t) => new Date(t).toISOString().slice(0, 10);
const ladderFor = (day) => ladders.find((l) => l.d === day) || null;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const link = (url, slot, day) => `${url}${url.includes("?") ? "&" : "/?"}utm_source=email&utm_medium=email&utm_campaign=daily&utm_content=${slot}-${day}`;

// ---------------------------------------------------------------- sending
export async function mailDue(env, now) {
  if (!env.RESEND_API_KEY || !env.SUPABASE_SERVICE_KEY) return;
  if ((await env.SOCIAL.get("PAUSED")) === "1" || (await env.SOCIAL.get("MAIL_PAUSED")) === "1") return;
  if (new Date(now).getUTCHours() < hourUtc(env)) return;
  const day = dayOf(now), key = `mail:day:${day}`;
  const rec = JSON.parse((await env.SOCIAL.get(key)) || "{}");
  if (rec.done) return;
  rec.sent = rec.sent || 0;
  const lad = ladderFor(day);
  if (!lad) {
    rec.error = { at: new Date(now).toISOString(), message: "No ladder for today in src/dailyladders.json: run tools/mail/ladders.ts" };
    return env.SOCIAL.put(key, JSON.stringify(rec), { expirationTtl: 40 * 86400 });
  }
  const yest = ladderFor(dayOf(now - 86400000));
  const cap = dailyCap(env);
  for (let i = 0; i < RUNS; i++) {
    const want = Math.min(BATCH, cap - rec.sent);
    if (want <= 0) { rec.done = true; break; }
    const b = await sbService(env, "bgw_mail_batch", { p_day: day, p_limit: want });
    if (!b.ok || !b.data) { rec.error = { at: new Date(now).toISOString(), status: b.status, message: errorText(b.data) || "Couldn't read the subscriber list from Supabase" }; break; }
    const subs = b.data.subs || [];
    rec.waiting = Math.max(0, (b.data.waiting || 0) - subs.length);
    if (!subs.length) { rec.done = true; break; }
    const emails = subs.map((s) => build(s, lad, yest, b.data.challenge || [], day, env));
    const res = await fetch("https://api.resend.com/emails/batch", {
      method: "POST",
      headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, "content-type": "application/json", "idempotency-key": `daily-${day}-${await hash(subs.map((s) => s.id).join(","))}` },
      body: JSON.stringify(emails),
    });
    const j = await res.json().catch(() => ({}));
    if (!res.ok) { rec.error = { at: new Date(now).toISOString(), status: res.status, message: errorText(j) || "Resend refused the emails" }; break; }
    rec.sent += subs.length;
    rec.last_at = new Date(now).toISOString();
    delete rec.error;
    const m = await sbService(env, "bgw_mail_mark_sent", { p_ids: subs.map((s) => s.id), p_day: day });
    if (!m.ok) { rec.error = { at: new Date(now).toISOString(), status: m.status, message: "Sent, but couldn't record it in Supabase. Resend won't send the same batch twice within 24 hours." }; break; }
    if (subs.length < want) { rec.done = true; break; }
  }
  if (rec.done && rec.waiting > 0) rec.capped = true;   // more subscribers than the daily cap
  await env.SOCIAL.put(key, JSON.stringify(rec), { expirationTtl: 40 * 86400 });
}

async function sbService(env, fn, args) {
  const k = env.SUPABASE_SERVICE_KEY, h = { apikey: k, "content-type": "application/json" };
  if (k.startsWith("eyJ")) h.authorization = `Bearer ${k}`;  // a legacy service_role JWT; the new sb_secret_ keys go in apikey only
  return rpc(fn, args, h);
}
async function rpc(fn, args, headers) {
  try {
    const r = await fetch(`${SB_URL}/rest/v1/rpc/${fn}`, { method: "POST", headers, body: JSON.stringify(args) });
    return { ok: r.ok, status: r.status, data: await r.json().catch(() => null) };
  } catch (err) {
    return { ok: false, status: 0, data: { message: String(err && err.message ? err.message : err) } };
  }
}
const errorText = (j) => (j && (j.message || j.msg || j.error || j.name)) || "";
async function hash(s) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].slice(0, 8).map((b) => b.toString(16).padStart(2, "0")).join("");
}

// ---------------------------------------------------------------- the email
const TILE = "display:inline-block;width:34px;height:38px;line-height:38px;margin:0 2px;border-radius:7px;font:800 20px/38px Arial,Helvetica,sans-serif;text-align:center;";
function tiles(word, style) {
  return [...word.toUpperCase()].map((c) => `<span style="${TILE}${style}">${e(c)}</span>`).join("");
}
function prettyDay(day) {
  return new Date(day + "T12:00:00Z").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
}

export function build(sub, lad, yest, challenge, day, env = {}) {
  const S = lad.s.toUpperCase(), T = lad.t.toUpperCase();
  const play = link(GAMES.ladder[1], "ladder", day);
  const unsub = `${SITE}/unsubscribe?t=${sub.token}`;
  const games = challenge.filter((a) => GAMES[a]).map((a) => ({ art: a, name: GAMES[a][0], url: link(GAMES[a][1], a, day), hook: GAMES[a][2] }));
  const others = Object.keys(GAMES).filter((a) => a !== "ladder" && !challenge.includes(a)).map((a) => ({ name: GAMES[a][0], url: link(GAMES[a][1], a, day) }));
  const hi = sub.name ? `Hi ${e(sub.name)},` : "Hi,";
  const blankRows = Math.max(1, Math.min(lad.p - 1, 6));
  const blank = `<tr><td align="center" style="padding:3px 0;font-size:0;line-height:0">${tiles("\u00a0".repeat(lad.s.length), "width:30px;height:34px;line-height:34px;background:#ffffff;border:2px dashed #c9c3b5;color:#ffffff;")}</td></tr>`;
  const ladderRows =
    `<tr><td align="center" style="padding:3px 0;font-size:0;line-height:0">${tiles(lad.s, "background:#2f8f4e;color:#ffffff;")}</td></tr>` +
    blank.repeat(blankRows) +
    `<tr><td align="center" style="padding:3px 0;font-size:0;line-height:0">${tiles(lad.t, "background:#f5c54a;color:#121212;")}</td></tr>`;
  const preheader = `Change one letter at a time, ${S} to ${T} in ${lad.p} moves.` + (games.length ? ` Plus today's Daily Challenge: ${games.map((g) => g.name).join(", ")}.` : "");
  const postal = env.MAIL_POSTAL_ADDRESS ? `<br>${e(env.MAIL_POSTAL_ADDRESS)}` : "";
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>Today's ladder</title></head>
<body style="margin:0;padding:0;background:#f4f4f1">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">${e(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f1"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:16px;font-family:Arial,Helvetica,sans-serif;color:#121212">
  <tr><td style="padding:22px 24px 0">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
      <td style="font:900 22px/1 Georgia,'Times New Roman',serif;color:#121212"><a href="${link(SITE, "logo", day)}" style="color:#121212;text-decoration:none">BGameWorld</a></td>
      <td align="right" style="font-size:13px;color:#6b6b6b">${e(prettyDay(day))}</td>
    </tr></table>
  </td></tr>
  <tr><td style="padding:18px 24px 0;font-size:16px;line-height:1.5">
    <p style="margin:0 0 10px">${hi}</p>
    <p style="margin:0">Here's today's word ladder. Change one letter at a time, and every step has to be a real word. Can you get from <b>${e(S)}</b> to <b>${e(T)}</b> in <b>${lad.p}</b> moves?</p>
  </td></tr>
  <tr><td style="padding:18px 24px 0">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#fbf8f1;border-radius:14px"><tr><td style="padding:18px 8px 16px">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0">${ladderRows}</table>
      <p style="margin:12px 0 16px;text-align:center;font-size:14px;color:#4a4a4a">${e(S)} to ${e(T)}, par ${lad.p}</p>
      <table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td style="border-radius:999px;background:#2f8f4e">
        <a href="${play}" style="display:inline-block;padding:14px 28px;font:800 16px/1 Arial,Helvetica,sans-serif;color:#ffffff;text-decoration:none;border-radius:999px">Climb today's ladder</a>
      </td></tr></table>
    </td></tr></table>
  </td></tr>
  ${games.length ? `<tr><td style="padding:22px 24px 0">
    <p style="margin:0 0 4px;font:800 13px/1.2 Arial,Helvetica,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#a1401b">Today's Daily Challenge</p>
    <p style="margin:0 0 10px;font-size:14px;color:#4a4a4a">Play all three to keep your Daily Challenge streak going.</p>
    ${games.map((g) => `<p style="margin:0 0 8px;font-size:15px;line-height:1.4"><a href="${g.url}" style="color:#1d4ed8;font-weight:700">${e(g.name)}</a> <span style="color:#4a4a4a">&middot; ${e(g.hook)}</span></p>`).join("")}
  </td></tr>` : ""}
  ${yest ? `<tr><td style="padding:16px 24px 0">
    <p style="margin:0 0 4px;font:800 13px/1.2 Arial,Helvetica,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#6b6b6b">Yesterday's ladder</p>
    <p style="margin:0;font-size:14px;line-height:1.5;color:#4a4a4a">A shortest route: ${yest.r.map((w) => e(w.toUpperCase())).join(" &rarr; ")}</p>
  </td></tr>` : ""}
  <tr><td style="padding:16px 24px 0;font-size:14px;line-height:1.6;color:#4a4a4a">
    More free puzzles today: ${others.map((g) => `<a href="${g.url}" style="color:#1d4ed8">${e(g.name)}</a>`).join(" &middot; ")}
  </td></tr>
  <tr><td style="padding:22px 24px 24px">
    <p style="margin:0;padding-top:14px;border-top:1px solid #e5e3dc;font-size:12.5px;line-height:1.55;color:#6b6b6b">
      You're getting this because you asked for the daily puzzle on BGameWorld.
      <a href="${unsub}" style="color:#6b6b6b">Unsubscribe</a> &middot; <a href="${SITE}/me/#email" style="color:#6b6b6b">Email settings</a> &middot; <a href="${SITE}/privacy/" style="color:#6b6b6b">Privacy</a><br>
      BGameWorld &middot; bgameworld.com${postal}
    </p>
  </td></tr>
</table>
</td></tr></table>
</body></html>`;
  const text = [
    `${sub.name ? `Hi ${sub.name},` : "Hi,"}`,
    "",
    `Today's word ladder: ${S} to ${T} in ${lad.p} moves. Change one letter at a time, and every step has to be a real word.`,
    `Climb it: ${play}`,
    "",
    ...(games.length ? ["Today's Daily Challenge:", ...games.map((g) => `- ${g.name}: ${g.url}`), ""] : []),
    ...(yest ? [`Yesterday's ladder, a shortest route: ${yest.r.map((w) => w.toUpperCase()).join(" > ")}`, ""] : []),
    `More free puzzles: ${SITE}/`,
    "",
    "You're getting this because you asked for the daily puzzle on BGameWorld.",
    `Unsubscribe: ${unsub}`,
    `BGameWorld, bgameworld.com${env.MAIL_POSTAL_ADDRESS ? `, ${env.MAIL_POSTAL_ADDRESS}` : ""}`,
  ].join("\n");
  return {
    from: FROM, to: [sub.email], reply_to: REPLY_TO,
    subject: `Today's ladder: ${S} to ${T} in ${lad.p}`,
    html, text,
    headers: { "List-Unsubscribe": `<${unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" },
    tags: [{ name: "type", value: "daily" }],
  };
}

// ---------------------------------------------------------------- pages: /unsubscribe, /api/mail/preview
export async function mailRoute(request, env, url) {
  if (url.pathname === "/api/mail/preview") return preview(env, url);
  const t = url.searchParams.get("t") || "";
  if (!UUID.test(t)) return page(400, "This link doesn't work", "The unsubscribe link looks incomplete. Use the link in your latest puzzle email, or turn the email off in your profile.", true);
  if (request.method === "POST") {
    const form = await request.text().catch(() => "");
    const r = await rpc("bgw_unsubscribe", { p_token: t }, { apikey: SB_PUBLIC, "content-type": "application/json" });
    const oneClick = /List-Unsubscribe=One-Click/i.test(form);      // the mail app's own Unsubscribe button
    if (!r.ok) return oneClick ? new Response("Try again later", { status: 503 }) : page(503, "Something went wrong", "We couldn't unsubscribe you just now. Please try again in a minute.", true);
    if (oneClick) return new Response("Unsubscribed", { status: 200 });
    if (!r.data || !r.data.ok) return page(404, "This link doesn't work", "We couldn't find that subscription. You may already be unsubscribed. You can check in your profile.", true);
    return page(200, "You're unsubscribed", `We won't send ${r.data.email ? e(r.data.email) : "you"} the daily puzzle email any more. Changed your mind? <a href="${SITE}/me/#email">Turn it back on in your profile</a>.`, false);
  }
  // A plain visit only asks: link checkers in some inboxes open every link, and mustn't unsubscribe anyone.
  return page(200, "Unsubscribe from the daily puzzle?", "You'll stop getting one puzzle email a day from BGameWorld. Your account, streaks and badges stay as they are.", false,
    `<form method="post" action="/unsubscribe?t=${e(t)}"><button type="submit">Unsubscribe</button></form><p><a href="${SITE}/">Keep it and play today's puzzles</a></p>`);
}

async function preview(env, url) {
  const day = /^\d{4}-\d{2}-\d{2}$/.test(url.searchParams.get("date") || "") ? url.searchParams.get("date") : dayOf(Date.now());
  const lad = ladderFor(day);
  if (!lad) return page(404, "No ladder that day", "src/dailyladders.json has no ladder for that date.", true);
  const r = await rpc("daily_seven_games", { d: day }, { apikey: SB_PUBLIC, "content-type": "application/json" });
  const challenge = Array.isArray(r.data) ? r.data : [];
  const m = build({ email: "you@example.com", name: "Puzzler", token: "00000000-0000-0000-0000-000000000000" }, lad, ladderFor(dayOf(Date.parse(day) - 86400000)), challenge, day, env);
  return new Response(m.html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex", "x-email-subject": encodeURIComponent(m.subject) } });
}

function page(status, title, text, isError, extra = "") {
  return new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>${e(title)} | BGameWorld</title>
<style>body{margin:0;background:#f4f4f1;font:17px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#121212}
main{max-width:520px;margin:12vh auto 0;padding:28px 24px;background:#fff;border-radius:16px}a.home{font:900 22px/1 Georgia,serif;color:#121212;text-decoration:none}
h1{font-size:26px;line-height:1.2;margin:22px 0 10px}p{color:#4a4a4a;margin:0 0 14px}a{color:#1d4ed8}
button{font:inherit;font-weight:700;color:#fff;background:${isError ? "#555" : "#b3261e"};border:0;border-radius:999px;padding:12px 26px;cursor:pointer;margin:6px 0 10px}</style></head>
<body><main><a class="home" href="${SITE}/">BGameWorld</a><h1>${e(title)}</h1><p>${text}</p>${extra}</main></body></html>`,
    { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex" } });
}

// ---------------------------------------------------------------- status for the admin page (no addresses)
export async function mailStatus(env, now) {
  const days = [];
  for (let i = 0; i < 7; i++) {
    const day = dayOf(now - i * 86400000), raw = await env.SOCIAL.get(`mail:day:${day}`);
    days.push({ day, ...(raw ? JSON.parse(raw) : {}) });
  }
  const last = ladders[ladders.length - 1];
  return {
    configured: { resend: Boolean(env.RESEND_API_KEY), supabase: Boolean(env.SUPABASE_SERVICE_KEY) },
    paused: (await env.SOCIAL.get("MAIL_PAUSED")) === "1",
    hour_utc: hourUtc(env), daily_cap: dailyCap(env),
    ladders_until: last ? last.d : null,
    days,
  };
}
