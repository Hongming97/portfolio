"""Link previews and search-engine files for the site.

Run after editing any page title or description:
    python src/site_meta.py
It (1) draws a 1200x630 preview card per page into docs/assets/og/,
(2) writes Open Graph / Twitter / canonical tags into each page between
<!-- meta:start --> and <!-- meta:end --> markers (idempotent), and
(3) writes docs/sitemap.xml and docs/robots.txt.
"""
from __future__ import annotations

import re
from datetime import date
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
BASE = "https://www.hongmingchan.com"
FONT_DIR = Path("C:/Windows/Fonts")

PAGES = [
    {"path": "", "slug": "home", "eyebrow": "CONTENT & COMMERCIAL ANALYTICS",
     "title": "Hong Ming Chan", "accent": "Hong Ming",
     "sub": "Turning viewership and revenue data into acquisition decisions. Case studies on public and synthetic data."},
    {"path": "cv/", "slug": "cv", "eyebrow": "CV · KUALA LUMPUR → SG · HK · DUBAI · AU",
     "title": "Hong Ming Chan: CV", "accent": "CV",
     "sub": "Business Analysis Manager, commercial & revenue analytics. 6+ years across streaming, e-commerce, food delivery and telco."},
    {"path": "case-studies/rpi/", "slug": "rpi", "eyebrow": "FLAGSHIP · REVENUE ATTRIBUTION",
     "title": "Which assets actually earn their keep?", "accent": "earn their keep",
     "sub": "The Relative Performance Index: what each title, course or feature earns against what it cost."},
    {"path": "case-studies/content-value/", "slug": "content-value", "eyebrow": "CASE STUDY 1 · BENCHMARKING",
     "title": "Which content is worth the money?", "accent": "worth the money",
     "sub": "Quartile benchmarks for 1,851 new Netflix releases by language, format and release window."},
    {"path": "case-studies/reach-vs-staying-power/", "slug": "reach", "eyebrow": "CASE STUDY 2 · SEGMENTATION",
     "title": "Reach vs staying power", "accent": "staying power",
     "sub": "2,592 Netflix Top 10 runs: 30% of titles earn 72% of the views. An action for each quadrant."},
    {"path": "case-studies/hit-classifier/", "slug": "hit-classifier", "eyebrow": "CASE STUDY 3 · PREDICTIVE ANALYTICS",
     "title": "Can you spot a hit before it launches?", "accent": "hit",
     "sub": "67% of the model's top picks were real hits on unseen 2026 titles, against a 25% base rate."},
    {"path": "case-studies/deck-automation/", "slug": "deck-automation", "eyebrow": "CASE STUDY 4 · AUTOMATION",
     "title": "Automating the weekly Top 20 deck", "accent": "Top 20",
     "sub": "Raw weekly extracts in, a validated, ranked and annotated PowerPoint out."},
]

DARK, ORANGE, ORANGE_SOFT = (23, 23, 23), (232, 104, 31), (254, 178, 115)
WHITE, GRAY = (255, 255, 255), (208, 213, 221)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


def wrap(draw, text, fnt, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            lines.append(line); line = w
    if line:
        lines.append(line)
    return lines


def card(p: dict) -> Path:
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), DARK)
    glow = Image.new("RGB", (W, H), DARK)
    g = ImageDraw.Draw(glow)
    g.ellipse((820, 300, 1380, 820), fill=ORANGE)
    g.ellipse((-260, -220, 200, 180), fill=(120, 55, 20))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(120)), 0.75)
    d = ImageDraw.Draw(img)
    x = 80
    d.text((x, 78), p["eyebrow"], font=font("segoeuib.ttf", 26), fill=ORANGE_SOFT)

    # Title: wrap, size down if needed, colour the accent phrase orange
    for size in (76, 68, 60):
        tf = font("segoeuib.ttf", size)
        lines = wrap(d, p["title"], tf, W - 2 * x)
        if len(lines) <= 2:
            break
    y = 130
    acc = p["accent"]
    for line in lines:
        cx = x
        i = line.find(acc) if acc in line else -1
        parts = [(line, WHITE)] if i < 0 else [(line[:i], WHITE), (acc, ORANGE_SOFT), (line[i + len(acc):], WHITE)]
        for txt, col in parts:
            d.text((cx, y), txt, font=tf, fill=col)
            cx += d.textlength(txt, font=tf)
        y += int(size * 1.18)

    sf = font("segoeui.ttf", 30)
    y += 18
    for line in wrap(d, p["sub"], sf, 900)[:3]:
        d.text((x, y), line, font=sf, fill=GRAY)
        y += 42

    # footer: monogram + url
    d.ellipse((x, 520, x + 56, 576), fill=ORANGE)
    mf = font("segoeuib.ttf", 22)
    d.text((x + 28, 548), "HM", font=mf, fill=WHITE, anchor="mm")
    d.text((x + 74, 532), "www.hongmingchan.com", font=font("segoeuib.ttf", 28), fill=WHITE)

    out = DOCS / "assets" / "og" / f"{p['slug']}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    return out


def tags(p: dict, title: str, desc: str) -> str:
    url = f"{BASE}/{p['path']}"
    img = f"{BASE}/assets/og/{p['slug']}.png"
    t, dsc = escape(title, quote=True), escape(desc, quote=True)
    return "\n".join([
        "<!-- meta:start -->",
        f'<link rel="canonical" href="{url}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Hong Ming Chan">',
        f'<meta property="og:title" content="{t}">',
        f'<meta property="og:description" content="{dsc}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{t}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{t}">',
        f'<meta name="twitter:description" content="{dsc}">',
        f'<meta name="twitter:image" content="{img}">',
        '<meta name="author" content="Hong Ming Chan">',
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Ccircle cx=%2232%22 cy=%2232%22 r=%2232%22 fill=%22%23e8681f%22/%3E%3Ctext x=%2232%22 y=%2241%22 font-family=%22Arial%22 font-weight=%22700%22 font-size=%2226%22 fill=%22white%22 text-anchor=%22middle%22%3EHM%3C/text%3E%3C/svg%3E">',
        "<!-- meta:end -->",
    ])


def main() -> None:
    for p in PAGES:
        card(p)
        f = DOCS / p["path"] / "index.html"
        html = f.read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip()
        desc = re.search(r'<meta name="description" content="(.*?)">', html, re.S).group(1)
        from html import unescape
        block = tags(p, unescape(title), unescape(desc))
        if "<!-- meta:start -->" in html:
            html = re.sub(r"<!-- meta:start -->.*?<!-- meta:end -->", lambda m: block, html, flags=re.S)
        else:
            html = html.replace('<link rel="stylesheet"', block + '\n<link rel="stylesheet"', 1)
        f.write_text(html, encoding="utf-8")

    today = date.today().isoformat()
    urls = "\n".join(
        f"  <url><loc>{BASE}/{p['path']}</loc><lastmod>{today}</lastmod><priority>{'1.0' if not p['path'] else '0.8'}</priority></url>"
        for p in PAGES
    )
    (DOCS / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        encoding="utf-8")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"{len(PAGES)} cards, tags, sitemap.xml and robots.txt written")


if __name__ == "__main__":
    main()
