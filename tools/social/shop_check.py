"""Checks every puzzle page of the built packs: nothing runs into the footer or off the page.

    python3 shop_check.py          # reads the cache shop_packs.py wrote
"""
import json, pathlib, tempfile
from playwright.sync_api import sync_playwright
import printables as pr, shop_packs as sp

def main():
    bad = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(); page = b.new_page()
        for pack in sp.PACKS:
            f = sp.CACHE / f'{pack["slug"]}.json'
            data = json.loads(f.read_text())
            doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{pr.SHEET_CSS}{sp.SHEET_EXTRA}{sp.PACK_CSS}</style></head><body>{"".join(data["fronts"])}</body></html>'
            tmp = pathlib.Path(tempfile.mkdtemp()) / "c.html"; tmp.write_text(doc)
            page.goto(f"file://{tmp}"); page.wait_for_timeout(300)
            res = page.evaluate("""() => [...document.querySelectorAll('.sheet')].map((s, i) => {
                const top = s.getBoundingClientRect().top, foot = s.querySelector('.foot').getBoundingClientRect().top - top;
                let low = 0, wide = 0;
                for (const el of s.querySelectorAll('.bank, .gwrap, .rows, .ladders, .how, h1')) {
                    const r = el.getBoundingClientRect(); low = Math.max(low, r.bottom - top);
                    wide = Math.max(wide, r.right - s.getBoundingClientRect().left);
                }
                return { i: i + 1, room: Math.round(foot - low), wide: Math.round(wide), page: Math.round(s.getBoundingClientRect().width) };
            })""")
            worst = min(res, key=lambda r: r["room"])
            over = [r for r in res if r["room"] < 4 or r["wide"] > r["page"] - 40]
            bad += len(over)
            print(f'{pack["slug"]}: {len(res)} pages, tightest {worst}, problems: {over[:6]}')
        b.close()
    print("problems:", bad)

if __name__ == "__main__":
    main()
