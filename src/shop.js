// Gumroad "Ping": Gumroad POSTs every sale here (Settings -> Advanced -> Ping on gumroad.com).
//   https://bgameworld.com/api/shop/ping?key=<shop ping key>
// The key is created in the database (public.shop_settings) and shown to admins in the
// Shop section of /admin/, where the full address can be copied. The sale is stored by
// public.shop_record_sale, which checks the key, so this needs no secret of its own.
const SB_URL = "https://hkcvtoozpeybwehqtiif.supabase.co";
const SB_KEY = "sb_publishable_CGTFNipWN_1IeG28m4upSg_n2HSsGai";

export async function shopRoute(request, env, url) {
  if (url.pathname !== "/api/shop/ping") return new Response("Not found", { status: 404 });
  if (request.method !== "POST") return new Response("Gumroad sends sales here with POST.", { status: 405 });
  const key = url.searchParams.get("key") || "";
  if (!/^[0-9a-f]{16,64}$/.test(key)) return new Response("Missing or bad key", { status: 403 });

  // Gumroad sends a form (application/x-www-form-urlencoded); accept JSON too.
  let sale = {};
  const type = request.headers.get("content-type") || "";
  try {
    if (type.includes("json")) sale = await request.json();
    else for (const [k, v] of (await request.formData()).entries()) sale[k] = typeof v === "string" ? v : "";
  } catch { return new Response("Could not read the sale", { status: 400 }); }

  const r = await fetch(`${SB_URL}/rest/v1/rpc/shop_record_sale`, {
    method: "POST",
    headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}`, "content-type": "application/json" },
    body: JSON.stringify({ p_key: key, p: sale }),
  });
  if (!r.ok) {
    const msg = await r.text();
    return new Response(/bad key/.test(msg) ? "Wrong key" : "Could not save the sale", { status: /bad key/.test(msg) ? 403 : 500 });
  }
  return new Response("ok");
}
