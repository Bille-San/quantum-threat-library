"""Take screenshots of the built site for a visual check. Usage: python tools/shot.py OUTDIR"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent / "dist"
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
pages = {"index": "index.html", "entry": "e/QTL-2026-0010.html", "use": "use.html"}
with sync_playwright() as p:
    b = p.chromium.launch()
    for label, (w, h) in {"desktop": (1200, 900), "mobile": (390, 800)}.items():
        pg = b.new_page(viewport={"width": w, "height": h})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        for name, rel in pages.items():
            pg.goto((root / rel).as_uri())
            if name == "index":
                pg.fill("#q", "liboqs")
                pg.wait_for_timeout(200)
                print(label, "search 'liboqs' ->", pg.inner_text("#count"))
                pg.fill("#q", "")
            pg.screenshot(path=str(out / f"{label}-{name}.png"), full_page=(name != "index"))
        print(label, "console errors:", errors)
    b.close()
