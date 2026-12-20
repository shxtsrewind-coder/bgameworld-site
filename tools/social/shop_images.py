"""Pictures for the Christmas shop, made from the built pack PDFs (shop_packs.py).

    python3 shop_images.py PDF_DIR [slug ...]

Writes, for each pack:
  shop/img/<slug>-cover.jpg, <slug>-1..3.jpg   cover and three puzzle pages for bgameworld.com/shop/ (no answer pages)
  PDF_DIR/gumroad/<slug>-cover.jpg (1280x720) and <slug>-thumb.jpg (600x600) to upload to Gumroad
plus the bundle's Gumroad pictures and the shop's og.jpg.
"""
import sys, subprocess, pathlib, tempfile
from PIL import Image
from playwright.sync_api import sync_playwright
import design as d, shop_packs as sp

SITE = d.SITE
IMG = SITE / "shop" / "img"
E = d.e

def render_page(pdf, n, width):
    tmp = pathlib.Path(tempfile.mkdtemp()) / "p"
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-f", str(n), "-l", str(n), "-singlefile", str(pdf), str(tmp)], check=True)
    im = Image.open(str(tmp) + ".png").convert("RGB")
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)

CARD = """<!doctype html><html><head><meta charset="utf-8"><style>{font}
*{{box-sizing:border-box}}html,body{{margin:0}}
.c{{width:{w}px;height:{h}px;position:relative;overflow:hidden;background:#0B1534;color:#fff;font-family:"Libre Franklin",sans-serif}}
.l{{position:absolute;left:0;right:0;top:0;height:26px;background-image:radial-gradient(circle at 16px 11px,#FF4D5E 6px,transparent 7px),radial-gradient(circle at 48px 15px,#FFD45C 6px,transparent 7px),radial-gradient(circle at 80px 11px,#4BD68B 6px,transparent 7px),radial-gradient(circle at 112px 15px,#5CB8FF 6px,transparent 7px);background-size:128px 26px;background-repeat:repeat-x}}
.t{{position:absolute;left:64px;top:96px;width:560px}}
.t b{{display:inline-block;background:#F2C14E;color:#1A1208;font:800 18px/1 "Libre Franklin";padding:9px 16px;border-radius:999px;letter-spacing:.04em}}
.t h1{{font:700 64px/1.02 "Zilla Slab",serif;margin:22px 0 16px}}
.t p{{font:500 24px/1.4 "Libre Franklin";color:#D5DCEE;margin:0 0 26px}}
.t .chips span{{display:inline-block;border:2px solid #F2C14E;color:#F2C14E;border-radius:999px;padding:8px 16px;font:700 18px/1 "Libre Franklin";margin:0 8px 10px 0}}
.t .price{{font:700 54px/1 "Libre Franklin";margin-top:14px}}
.f{{position:absolute;right:40px;top:70px;width:560px;height:620px}}
.f img{{position:absolute;width:300px;border-radius:8px;box-shadow:0 18px 40px rgba(0,0,0,.5)}}
.brand{{position:absolute;left:64px;bottom:46px;background:#fff;border-radius:10px;padding:6px 12px}}.brand img{{width:120px;display:block}}
</style></head><body><div class="c">{body}</div></body></html>"""

def fan(paths, positions):
    return "".join(f'<img src="file://{p}" style="left:{x}px;top:{y}px;transform:rotate({r}deg);width:{w}px">' for p, (x, y, r, w) in zip(paths, positions))

def shoot(page, html, out, w, h):
    tmp = pathlib.Path(tempfile.mkdtemp()) / "c.html"; tmp.write_text(html)
    page.set_viewport_size({"width": w, "height": h}); page.goto(f"file://{tmp}"); page.wait_for_timeout(300)
    page.screenshot(path=str(out), type="jpeg", quality=88)

def main(pdf_dir, only):
    pdf_dir = pathlib.Path(pdf_dir); gum = pdf_dir / "gumroad"; gum.mkdir(exist_ok=True); IMG.mkdir(parents=True, exist_ok=True)
    tmpd = pathlib.Path(tempfile.mkdtemp())
    with sync_playwright() as pw:
        b = pw.chromium.launch(); page = b.new_page()
        for pack in sp.PACKS:
            s = pack["slug"]
            if only and s not in only: continue
            pdf = pdf_dir / f"BGameWorld-{s}.pdf"
            cover = render_page(pdf, 1, 600); cover.save(IMG / f"{s}-cover.jpg", quality=84)
            big = render_page(pdf, 1, 900); big.save(tmpd / f"{s}-c.png")
            (_, e), (_, m), _h = sp.levels_of(pack)
            for i, n in enumerate((4, 5 + e, 6 + e + m), 1):    # the first easy, medium and hard puzzles
                pg = render_page(pdf, n, 600); pg.save(IMG / f"{s}-{i}.jpg", quality=84)
                if i >= 2: render_page(pdf, n, 900).save(tmpd / f"{s}-{i - 1}.png")
            body = (f'<div class="l"></div><div class="t"><b>INSTANT PDF DOWNLOAD</b><h1>{E(pack["title"])}</h1><p>{E(pack["sub"])}</p>'
                    f'<div class="chips">{"".join(f"<span>{E(c)}</span>" for c in pack["chips"])}</div></div>'
                    f'<div class="f">{fan([tmpd / f"{s}-2.png", tmpd / f"{s}-1.png", tmpd / f"{s}-c.png"], [(250, 40, 9, 290), (150, 20, 3, 290), (20, 30, -6, 320)])}</div>'
                    f'<div class="brand"><img src="file://{SITE}/logo.webp"></div>')
            shoot(page, CARD.format(font=d.FONT, w=1280, h=720, body=body), gum / f"{s}-cover.jpg", 1280, 720)
            body = f'<div class="l"></div><div class="f" style="left:0;right:0;top:40px;width:600px;height:560px">{fan([tmpd / f"{s}-1.png", tmpd / f"{s}-c.png"], [(250, 50, 8, 300), (110, 20, -4, 360)])}</div>'
            shoot(page, CARD.format(font=d.FONT, w=600, h=600, body=body), gum / f"{s}-thumb.jpg", 600, 600)
            print(s, "pictures done")
        covers = [IMG / f'{p["slug"]}-cover.jpg' for p in reversed(sp.PACKS) if p["slug"] != "christmas-word-search-book"]
        pos = [(0, 70, -12, 250), (100, 40, -4, 250), (200, 40, 4, 250), (300, 70, 12, 250)]
        body = (f'<div class="l"></div><div class="t"><b>BEST VALUE</b><h1>Christmas Bundle</h1><p>All four Christmas puzzle packs, 400 pages of puzzles: '
                f'word searches, large print, kids\' puzzles and word ladders.</p><div class="chips"><span>4 packs</span><span>Answer keys</span><span>Save $7</span></div></div>'
                f'<div class="f" style="top:120px">{fan(covers, pos)}</div><div class="brand"><img src="file://{SITE}/logo.webp"></div>')
        shoot(page, CARD.format(font=d.FONT, w=1280, h=720, body=body), gum / "christmas-bundle-cover.jpg", 1280, 720)
        body = f'<div class="l"></div><div class="f" style="left:20px;top:110px;width:600px;height:500px">{fan(covers, [(0, 40, -12, 220), (90, 20, -4, 220), (180, 20, 4, 220), (270, 40, 12, 220)])}</div>'
        shoot(page, CARD.format(font=d.FONT, w=600, h=600, body=body), gum / "christmas-bundle-thumb.jpg", 600, 600)
        body = (f'<div class="l"></div><div class="t" style="top:120px;width:520px"><b>PRINTABLE PDF PACKS</b><h1>The Christmas Puzzle Shop</h1>'
                f'<p>Word searches, large print, kids\' puzzles and word ladders. Answer keys included.</p></div>'
                f'<div class="f" style="top:110px;right:10px">{fan(covers, [(0, 50, -12, 230), (95, 25, -4, 230), (190, 25, 4, 230), (285, 50, 12, 230)])}</div>')
        shoot(page, CARD.format(font=d.FONT, w=1200, h=630, body=body), IMG / "og.jpg", 1200, 630)
        b.close()
    print("done")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
