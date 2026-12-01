#!/usr/bin/env python3
"""Renders the portfolio PDFs (print/es.html, print/en.html) with Chrome via Playwright.
    python3 build.py && python3 tools/make_pdf.py [--chrome /path/to/chrome]
Output: archvizdm-portfolio-es.pdf and archvizdm-portfolio-en.pdf at the site root (16:9, 1920 x 1080 px),
plus assets/brand/portfolio-cover.jpg (first page, used on the home).
Project photos are downsized on the fly (max 1440 px, JPEG q64) so the PDFs stay light.
Needs: pip install playwright pillow"""
import io
import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
chrome = sys.argv[sys.argv.index("--chrome") + 1] if "--chrome" in sys.argv else None
_cache = {}
THUMBS = [0, 3, 6, 9, 14, 17, 18]  # pages shown as thumbnails on the home (0 = cover)


def small(route):
    path = Path(route.request.url.replace("file://", ""))
    if path not in _cache:
        im = Image.open(path).convert("RGB")
        im.thumbnail((1440, 1440))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=64, optimize=True, progressive=True)
        _cache[path] = buf.getvalue()
    route.fulfill(body=_cache[path], content_type="image/jpeg")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch(args=["--no-sandbox"])
        for lang in ("es", "en"):
            pg = b.new_page(viewport={"width": 1920, "height": 1080})
            pg.route("**/assets/projects/**/*.jpg", small)
            pg.goto((ROOT / "print" / f"{lang}.html").as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_function("[...document.images].every(i => i.complete)")
            if lang == "es":
                pg.screenshot(path=str(ROOT / "assets" / "brand" / "portfolio-cover.png"), clip={"x": 0, "y": 0, "width": 1920, "height": 1080})
                Image.open(ROOT / "assets" / "brand" / "portfolio-cover.png").convert("RGB").resize((1200, 675), Image.LANCZOS).save(ROOT / "assets" / "brand" / "portfolio-cover.jpg", quality=82)
                (ROOT / "assets" / "brand" / "portfolio-cover.png").unlink()
            if lang == "es":  # page thumbnails for the home band
                secs = pg.query_selector_all(".pg")
                for k, idx in enumerate(THUMBS):
                    if idx < len(secs):
                        png = ROOT / "assets" / "brand" / f"portfolio-p{k + 1}.png"
                        secs[idx].screenshot(path=str(png))
                        Image.open(png).convert("RGB").resize((800, 450), Image.LANCZOS).save(png.with_suffix(".jpg"), quality=80)
                        png.unlink()
            out = ROOT / f"archvizdm-portfolio-{lang}.pdf"
            pg.pdf(path=str(out), width="1920px", height="1080px", print_background=True, prefer_css_page_size=True)
            print(f"{out.name}: {out.stat().st_size / 1e6:.1f} MB")
        b.close()


if __name__ == "__main__":
    main()
