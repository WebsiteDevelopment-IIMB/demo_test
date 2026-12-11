#!/usr/bin/env python3
"""Turns config.json, templates/, static/ and inventory/ into the website in _site/."""
import hashlib, html, json, os, re, shutil, unicodedata
from datetime import date
from itertools import groupby
from pathlib import Path
from urllib.parse import quote, urlparse

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".avif"}
WARNINGS = []
PLACEHOLDER = ('<svg class="placeholder" viewBox="0 0 200 250" role="img" aria-label="Photos coming soon">'
               '<path fill="none" stroke="currentColor" stroke-width="2" d="M30 235V105a70 70 0 0 1 140 0v130z'
               'M55 235V110a45 45 0 0 1 90 0v125M100 65v170M55 160h90"/></svg>')


def warn(message):
    WARNINGS.append(message)
    print(f"::warning::{message}")


def esc(value):
    return html.escape(str(value), quote=True)


def fill(name, values):
    text = (ROOT / "templates" / name).read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], text)


def natural(path):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", path.name.lower())]


def read_text(path):
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16").strip()
    try:
        return data.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace").strip()


def one_line(text):
    return " ".join(text.split())


def slugify(name, used):
    slug = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-") or "home-" + hashlib.sha1(name.encode()).hexdigest()[:8]
    while slug in used:
        slug += "-2"
    used.add(slug)
    return slug


def listing_type(text, price, name):
    text = text.lower()
    if "rent" in text or "lease" in text:
        return "rent"
    if "sale" in text or "sell" in text:
        return "sale"
    guess = "rent" if re.search(r"month|rent|lease|/\s*mo\b|\bpcm\b|per week", price.lower()) else "sale"
    warn(f"{name}: add listing.txt containing Sale or Rent. Showing it as For {guess} for now.")
    return guess


def furnishing(text, name):
    key = re.sub(r"[^a-z]", "", text.lower())
    if key.startswith(("semi", "part")):
        return "semi", "Semi-furnished"
    if key.startswith(("un", "non", "not", "bare")):
        return "unfurnished", "Unfurnished"
    if key.startswith(("full", "furnish")):
        return "furnished", "Furnished"
    warn(f"{name}: furnish.txt should say Furnished, Semi-furnished or Unfurnished.")
    return "unknown", "Furnishing on request"


def price_value(price):
    """Used only for sorting. Understands Cr, Lakh, million and k."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(crores?|cr|lakhs?|lacs?|million|mn|l|m|k)(?![a-z]))?", price.lower())
    if not m:
        return 0
    factor = {"c": 1e7, "l": 1e5, "m": 1e6, "k": 1e3}.get((m.group(2) or "")[:1], 1)
    return float(m.group(1).replace(",", "")) * factor


def rich_text(text):
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        for bullet, group in groupby(lines, lambda line: line[0] in "-•*"):
            if bullet:
                out.append("<ul>" + "".join(f"<li>{esc(line[1:].strip())}</li>" for line in group) + "</ul>")
            else:
                out.append(f"<p>{esc(' '.join(group))}</p>")
    return "".join(out)


def publish_photos(folder, dest):
    files = [f for f in folder.iterdir() if f.is_file() and not f.is_symlink() and not f.name.startswith(".")]
    files.sort(key=lambda f: (not f.stem.lower().startswith("cover"), natural(f)))
    done = []
    for f in files:
        kind = f.suffix.lower()
        if kind in (".heic", ".heif"):
            warn(f"{folder.name}/{f.name}: HEIC is not supported. Save as JPG and upload again.")
        if kind not in PHOTO_TYPES:
            continue
        try:
            with Image.open(f) as source:
                image = ImageOps.exif_transpose(source).convert("RGBA")
            # A fresh canvas keeps GPS and camera data out of the published copy.
            clean = Image.new("RGB", image.size, (12, 9, 6))
            clean.paste(image, mask=image.getchannel("A"))
            number = f"{len(done) + 1:02d}"
            versions = [(f"{number}.webp", 1920), (f"{number}-s.webp", 800)]
            if not done:
                versions.append(("share.jpg", 1200))  # link preview image
            for filename, size in versions:
                copy = clean.copy()
                copy.thumbnail((size, size))
                copy.save(dest / filename, quality=82)
            done.append(number)
        except Exception as error:
            warn(f"{folder.name}/{f.name}: could not read this photo ({error}).")
    return done


def load_properties():
    base = ROOT / "inventory"
    folders = [f for f in base.iterdir() if f.is_dir() and not f.is_symlink()
               and not f.name.startswith((".", "_"))] if base.is_dir() else []
    properties, used = [], set()
    for folder in sorted(folders, key=natural, reverse=True):  # highest number shows first
        data = {f.name.lower().split(".")[0]: read_text(f) for f in folder.iterdir()
                if f.is_file() and not f.is_symlink() and f.name.lower().endswith(".txt")}
        if not data:
            warn(f"{folder.name}: no .txt files, so it was skipped. Is there an extra folder inside?")
            continue
        status = one_line(data.get("status", "")).capitalize()
        if status == "Hidden":
            continue
        for key in ("title", "price", "location", "description"):
            if not data.get(key):
                warn(f"{folder.name}: {key}.txt is missing or empty.")
        slug = slugify(folder.name, used)
        dest = OUT / "photos" / slug
        dest.mkdir(parents=True)
        price = one_line(data.get("price", "")) or "Price on request"
        kind = listing_type(data.get("listing", ""), price, folder.name)
        furnish_key, furnish = furnishing(data.get("furnish") or data.get("furnishing", ""), folder.name)
        offer = "For rent" if kind == "rent" else "For sale"
        properties.append({
            "slug": slug, "price": price, "value": price_value(price), "type": kind,
            "offer": offer, "seal": status or offer,
            "furnish_key": furnish_key, "furnish": furnish,
            "title": one_line(data.get("title", "")) or folder.name.replace("-", " ").title(),
            "location": one_line(data.get("location", "")) or "Location on request",
            "description": data.get("description") or "Contact us for full details.",
            "photos": publish_photos(folder, dest),
        })
    return properties


def card(p):
    image = (f'<img src="photos/{p["slug"]}/{p["photos"][0]}-s.webp" alt="{esc(p["title"])}" loading="lazy">'
             if p["photos"] else PLACEHOLDER)
    search = esc(f"{p['title']} {p['location']}".lower())
    return f"""<article class="card" data-type="{p['type']}" data-furnish="{p['furnish_key']}" data-price="{p['value']}" data-search="{search}">
<a href="property/{p['slug']}/">
<div class="window"><div class="glass">{image}</div><span class="seal">{esc(p['seal'])}</span></div>
<h3>{esc(p['title'])}</h3>
<p>{esc(p['location'])}</p>
<p class="price">{esc(p['price'])}</p>
<p>{p['offer']}, {p['furnish'].lower()}</p>
</a></article>"""


def castle():
    """An original castle skyline, drawn in code."""
    parts = ['<defs><radialGradient id="glow" cx="50%" cy="100%" r="90%">'
             '<stop offset="0" stop-color="#ffdc85"/><stop offset="1" stop-color="#3a2408"/></radialGradient></defs>']

    def rect(x, y, w, h):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>')

    def battlements(x, y, w):
        for i in range(x, x + w - 10, 22):
            rect(i, y - 11, 12, 11)

    def window(x, y):
        parts.append(f'<path class="lit" d="M{x - 5} {y}v-17a5 5 0 0 1 10 0v17z"/>')

    def tower(cx, w, h, roof):
        top, half = 420 - h, w // 2
        rect(cx - half, top, w, h)
        parts.append(f'<path d="M{cx - half - 9} {top}L{cx} {top - roof}L{cx + half + 9} {top}z"/>')
        parts.append(f'<path class="flag" d="M{cx} {top - roof}v-22l24 6-24 7"/>')
        for y in range(top + 45, 390, 62):
            window(cx, y)

    rect(90, 335, 1020, 85)
    battlements(90, 335, 1020)
    tower(600, 90, 285, 105)
    rect(465, 245, 270, 175)
    battlements(465, 245, 270)
    for x in range(500, 701, 40):
        window(x, 300)
    for spec in ((130, 62, 150, 80), (285, 76, 190, 105), (440, 66, 240, 120),
                 (760, 66, 240, 120), (915, 76, 190, 105), (1070, 62, 150, 80)):
        tower(*spec)
    parts.append('<path fill="url(#glow)" d="M562 420v-55a38 38 0 0 1 76 0v55z"/>')
    return ('<svg class="castle" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            + "".join(parts) + "</svg>")


def render(shared, target, root, title, summary, content, path=None, image=None):
    social = (f'<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}">'
              f'<meta property="og:description" content="{esc(summary)}">')
    if SITE_URL and path is not None:
        social += f'<link rel="canonical" href="{esc(SITE_URL)}/{path}">'
    if SITE_URL and image:
        social += f'<meta property="og:image" content="{esc(SITE_URL)}/{image}">'
    page = fill("layout.html", {**shared, "root": root, "title": esc(title), "meta": esc(summary),
                                "social": social, "content": content})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")


def main():
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    config.setdefault("registration", "")
    brand = f'{config["initials"]} {config["word"]}'
    shared = {key: esc(value) for key, value in config.items()}
    shared.update(brand=esc(brand), year=str(date.today().year),
                  tel=re.sub(r"[^\d+]", "", config["phone"]),
                  wa=re.sub(r"\D", "", config["whatsapp"]))

    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "static", OUT / "static")
    properties = load_properties()
    cover = next((f"photos/{p['slug']}/share.jpg" for p in properties if p["photos"]), None)

    home = fill("home.html", {**shared, "castle": castle(), "cards": "\n".join(map(card, properties)),
                              "empty": "hidden" if properties else ""})
    render(shared, OUT / "index.html", "./", f"{brand} | Homes for sale and rent",
           config["tagline"], home, "", cover)

    for p in properties:
        base = f"../../photos/{p['slug']}/"
        main_photo, thumbs = PLACEHOLDER, ""
        if p["photos"]:
            main_photo = (f'<button class="zoom" aria-label="Enlarge photo"><img id="main-photo" '
                          f'src="{base}{p["photos"][0]}.webp" alt="{esc(p["title"])}"></button>')
            thumbs = "".join(f'<button data-src="{base}{n}.webp" aria-label="Show photo {int(n)}">'
                             f'<img src="{base}{n}-s.webp" alt="" loading="lazy"></button>' for n in p["photos"])
        body = fill("property.html", {
            **shared, "name": esc(p["title"]), "price": esc(p["price"]), "seal": esc(p["seal"]),
            "offer": p["offer"], "furnish": p["furnish"], "location": esc(p["location"]),
            "description": rich_text(p["description"]), "main_photo": main_photo, "thumbs": thumbs,
            "subject": quote(f"Enquiry: {p['title']}, {p['location']}"), "map": quote(p["location"])})
        render(shared, OUT / "property" / p["slug"] / "index.html", "../../", f"{p['title']} | {brand}",
               f"{p['offer']}: {p['price']}, {p['location']}", body, f"property/{p['slug']}/",
               f"photos/{p['slug']}/share.jpg" if p["photos"] else None)

    home_path = (urlparse(SITE_URL).path.rstrip("/") if SITE_URL else "") + "/"
    render(shared, OUT / "404.html", home_path, f"Page not found | {brand}", "Page not found",
           '<section class="wrap center"><h2>This home may have found its owner</h2>'
           '<p>The page you asked for is no longer here.</p>'
           f'<p><a class="btn solid" href="{home_path}#collection">See current properties</a></p></section>')

    (OUT / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#0a0705"/>'
        '<path d="M9 59V29a23 23 0 0 1 46 0v30" fill="none" stroke="#c9a24b" stroke-width="3"/>'
        '<text x="32" y="46" text-anchor="middle" font-family="Georgia,serif" font-size="22" font-weight="bold" '
        f'fill="#f8e7ae">{esc(config["initials"])}</text></svg>', encoding="utf-8")

    if SITE_URL:
        links = [""] + [f"property/{p['slug']}/" for p in properties]
        (OUT / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{esc(SITE_URL)}/{link}</loc></url>" for link in links)
            + "</urlset>", encoding="utf-8")

    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6
    if size > 800:
        warn(f"The site is {size:.0f} MB and the limit is 1 GB. Remove old listings.")
    report = f"## {len(properties)} properties published ({size:.1f} MB)\n"
    report += "".join(f"- {p['title']}: {len(p['photos'])} photos\n" for p in properties)
    if WARNINGS:
        report += "\n### Please check\n" + "".join(f"- {w}\n" for w in WARNINGS)
    print(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report)


if __name__ == "__main__":
    main()
