"""New looks for the puzzle posts and Pins (December 2026 redesign).

Each theme reuses design.post_html (same puzzle visuals and size checks) and adds its own CSS and decoration:
  xmas  - Christmas Night: deep navy sky, falling snow, a string of lights, gold and red accents
  pop   - Bold Pop: the game's own colour full-bleed, chunky black outlines and hard shadows, a sticker
  book  - Puzzle Book: cream newsprint page, navy ink, a red rubber stamp

    python3 themes.py   # renders samples of every theme to theme-samples/ in the system temp folder
"""
import design as d

SNOW = ("radial-gradient(2px 2px at 18px 24px,rgba(255,255,255,.85) 50%,transparent 51%),"
        "radial-gradient(1.6px 1.6px at 70px 80px,rgba(255,255,255,.7) 50%,transparent 51%),"
        "radial-gradient(2.4px 2.4px at 110px 40px,rgba(255,255,255,.55) 50%,transparent 51%),"
        "radial-gradient(1.4px 1.4px at 40px 110px,rgba(255,255,255,.7) 50%,transparent 51%),"
        "radial-gradient(1.8px 1.8px at 95px 125px,rgba(255,255,255,.45) 50%,transparent 51%)")

CSS = {
"xmas": f"""
.xmas{{background:radial-gradient(130% 75% at 50% 0%,#1E3270 0%,#0F1D48 52%,#091333 100%);color:#fff}}
.xmas::before{{content:"";position:absolute;inset:0;background-image:{SNOW};background-size:140px 140px;opacity:.55;pointer-events:none}}
.xmas::after{{content:"";position:absolute;left:0;right:0;bottom:0;height:120px;background:linear-gradient(180deg,transparent,rgba(255,255,255,.07));pointer-events:none}}
.xmas>*{{position:relative;z-index:1}}
.xmas .lights{{position:absolute;left:0;right:0;top:0;height:40px;z-index:2}}
.xmas .band{{background:transparent;padding:40px 26px 0}}
.xmas .band .ic{{background:var(--tile);border:0;box-shadow:0 0 0 3px #fff,0 0 26px var(--tile)}}
.xmas .band b{{color:#fff}}
.xmas .band small{{color:#F4C95D;text-transform:uppercase;letter-spacing:.13em;font-size:12.5px;font-weight:700}}
.xmas h1{{color:#fff;text-shadow:0 2px 18px rgba(0,0,0,.35)}}
.xmas h1 em,.xmas h1 b{{color:#F4C95D;font-style:normal}}
.xmas .sub,.xmas .hint{{color:#C9D4F2}}.xmas .hint b{{color:#fff}}
.xmas .t.blank{{background:#fff;color:#0F1D48;border-color:#fff}}
.xmas .t.q{{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.6);color:#fff}}
.xmas .t:not(.blank):not(.q){{box-shadow:0 0 0 2px rgba(255,255,255,.85),0 0 22px rgba(255,255,255,.25)}}
.xmas .scs{{border-color:rgba(255,255,255,.55)}}
.xmas .sl{{border-color:rgba(255,255,255,.55);color:#C9D4F2}}
.xmas .wr{{color:#fff;border-bottom-color:rgba(255,255,255,.18)}}.xmas .wr.secret{{border-color:#fff;color:#C9D4F2}}
.xmas .alist li{{color:#C9D4F2;border-top-color:rgba(255,255,255,.18)}}.xmas .alist li b{{color:#fff}}
.xmas .alist li.good b:first-child{{background:#3A8B55;color:#fff}}
.xmas .close div{{color:#fff;border-top-color:rgba(255,255,255,.18)}}.xmas .close span{{color:#C9D4F2}}
.xmas .moves{{color:#fff}}
.xmas .foot{{border-top:2px solid rgba(255,255,255,.2)}}
.xmas .pill{{background:#D7263D;color:#fff;box-shadow:0 6px 20px rgba(215,38,61,.5);font-weight:700}}
""",
"pop": """
.pop{background:var(--tile)}
.pop::before{content:"";position:absolute;inset:0;background:radial-gradient(rgba(0,0,0,.09) 1.3px,transparent 1.7px) 0 0/13px 13px;pointer-events:none}
.pop>*{position:relative;z-index:1}
.pop .band{background:transparent;padding:24px 26px 0}
.pop .band .ic{border:3px solid #121212;box-shadow:3px 3px 0 #121212}
.pop .band b{font:400 23px/1 "Archivo Black",sans-serif;text-transform:uppercase;letter-spacing:.01em}
.pop .band small{font:800 12.5px/1.2 "Inter",sans-serif;text-transform:uppercase;letter-spacing:.12em;margin-top:6px}
.pop h1{font:400 42px/1.04 "Archivo Black",sans-serif;letter-spacing:-.015em}
.pop.pin h1{font-size:44px}
.pop .sub{color:#121212;font:600 17px/1.35 "Inter",sans-serif}
.pop .vis>div:first-child{background:#fff;border:3px solid #121212;border-radius:22px;box-shadow:7px 7px 0 #121212;padding:12px 14px}
.pop .t{border:2.5px solid #121212;box-shadow:2.5px 2.5px 0 #121212}
.pop .t.q{box-shadow:none}
.pop .foot{border-top:0;padding:4px 0 22px}
.pop .pill{background:#FFD23F;color:#121212;border:3px solid #121212;box-shadow:4px 4px 0 #121212;font:800 16px/1 "Inter",sans-serif;padding:13px 18px}
.pop .vis{position:relative;padding:6px 0 10px}
.pop .sticker{position:absolute;top:-4px;right:-8px;z-index:3;width:100px;height:100px;border-radius:50%;background:#fff;border:3px solid #121212;
  box-shadow:3px 3px 0 #121212;display:grid;place-items:center;text-align:center;transform:rotate(9deg);font:400 15px/1.05 "Archivo Black",sans-serif;color:#121212}
""",
"book": """
.book{background:#F6EFDD;background-image:repeating-linear-gradient(0deg,transparent 0 29px,rgba(40,70,140,.09) 29px 30px);color:#1D2B4F}
.book::before{content:"";position:absolute;inset:12px;border:2px solid #1D2B4F;border-radius:4px;box-shadow:inset 0 0 0 4px #F6EFDD,inset 0 0 0 5px #1D2B4F;pointer-events:none}
.book>*{position:relative;z-index:1}
.book .band{background:transparent;margin:30px 34px 0;padding:0 0 10px;border-bottom:2px solid #1D2B4F;gap:12px}
.book .band .ic{width:44px;height:44px;border:2px solid #1D2B4F;border-radius:8px;background:var(--tile)}
.book .band .ic svg{width:30px;height:30px}
.book .band b{font:700 15px/1 "Bitter",serif;text-transform:uppercase;letter-spacing:.2em;color:#1D2B4F}
.book .band small{font:400 14px/1.2 "Anonymous Pro",monospace;color:#5A6585;margin-top:5px}
.book .body{padding:18px 34px 0}
.book h1{color:#1D2B4F}
.book .sub{font:italic 400 19px/1.35 "Lora",serif;color:#4B5675}
.book .t.blank,.book .lt,.book .sct{background:#FFFCF3;color:#1D2B4F;border-color:#1D2B4F}
.book .t.q{background:transparent;border-color:#1D2B4F}
.book .t:not(.blank):not(.q){border:2.5px solid #1D2B4F}
.book .foot{margin:0 34px 14px;border-top:2px dashed #1D2B4F}
.book .pill{background:#1D2B4F;color:#F6EFDD;border-radius:8px;font:700 15px/1 "Anonymous Pro",monospace;letter-spacing:.04em}
.book .stamp{position:absolute;top:38px;right:36px;z-index:3;padding:8px 12px;border:3px solid #C8323C;border-radius:8px;color:#C8323C;
  font:700 15px/1.1 "Anonymous Pro",monospace;letter-spacing:.12em;text-transform:uppercase;transform:rotate(-8deg);opacity:.85;text-align:center}
""",
}

BULBS = ["#E63946", "#F4C95D", "#2A9D8F", "#5DADE2", "#F28C28"]
def _lights(w):
    n = w // 34; out = [f'<svg class="lights" viewBox="0 0 {w} 40" width="{w}" height="40" aria-hidden="true">',
                       f'<path d="M0 6 Q{w/4} 22 {w/2} 8 T{w} 6" fill="none" stroke="#2E3B2C" stroke-width="2"/>']
    import math
    for i in range(n):
        x = 17 + i * 34; t = x / w
        y = 6 + 14 * math.sin(math.pi * (t * 2 % 1)) * (1 if t < .5 else .9) + 2
        c = BULBS[i % len(BULBS)]
        out.append(f'<g transform="translate({x:.1f} {y:.1f})"><rect x="-2.5" y="0" width="5" height="5" rx="1" fill="#3A4A38"/>'
                   f'<ellipse cx="0" cy="12" rx="5.5" ry="8" fill="{c}"/><ellipse cx="0" cy="12" rx="10" ry="13" fill="{c}" opacity=".22"/>'
                   f'<ellipse cx="-1.8" cy="9" rx="1.6" ry="2.6" fill="#fff" opacity=".6"/></g>')
    return "".join(out) + "</svg>"

STICKER = {"ladder": "Can you<br>beat par?", "wordezy": "Can you<br>get it?", "scramble": "Can you<br>solve it?",
           "warmezy": "Hot or<br>cold?", "search": "Spot it<br>fast!", "letterezy": "Find the<br>word!", "lingoezy": "Do you<br>know it?",
           "sortezy": "Can you<br>sort it?", "linkezy": "Connect<br>them all!"}

def theme_for(day):
    """The look for a post on this day (a date or "YYYY-MM-DD..."): Christmas Night until 6 January 2027, then Bold Pop."""
    return "xmas" if str(day)[:10] <= "2027-01-06" else "pop"

def post_html(p, kind="fb", theme="pop", cta=None, cls="", css=""):
    w = 540 if kind == "fb" else 500
    if cta is None: cta = "Play free: link in comments" if kind == "fb" else "Tap to play free"
    h = d.post_html(p, kind, cta=cta, cls=f"themed {theme} {cls}".strip(), css=CSS[theme] + css)
    deco = ""
    if theme == "xmas": deco = _lights(w)
    elif theme == "book": deco = f'<div class="stamp">Daily<br>puzzle</div>'
    if theme == "pop" and "ans" not in cls.split():  # the sticker sits on the puzzle card's corner, clear of the headline
        h = h.replace('</div></div></div>\n<div class="foot">', f'</div><div class="sticker">{STICKER.get(p["game"], "Can you<br>solve it?")}</div></div></div>\n<div class="foot">', 1)
    return h.replace('<div class="band">', deco + '<div class="band">', 1)


if __name__ == "__main__":
    import pathlib, tempfile
    from playwright.sync_api import sync_playwright
    import render, dec2
    P = {p["id"]: p for p in dec2.build_puzzles()}
    samples = [("p174", "pin"), ("p173", "fb"), ("p175", "pin"), ("p177", "fb")]
    out = pathlib.Path(tempfile.gettempdir()) / "theme-samples"; out.mkdir(exist_ok=True); tmp = pathlib.Path(tempfile.mkdtemp())
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for theme in CSS:
            for pid, kind in samples:
                w, h = (540, 675) if kind == "fb" else (500, 750)
                pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
                f = tmp / f"{theme}-{pid}.html"; f.write_text(post_html(P[pid], kind, theme))
                pg.goto(f"file://{f}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
                rep = pg.evaluate(render.CHECK)
                pg.locator(".post").screenshot(path=str(out / f"{theme}-{pid}-{kind}.png"))
                print(theme, pid, kind, rep["bad"] or "fits")
                pg.close()
        b.close()
