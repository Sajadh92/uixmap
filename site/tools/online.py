"""What the public site needs on top of the page: its own fonts, the headers, a page for a wrong address.
build.py --online calls it. The fonts come from Google Fonts once, into site/.fonts, and are served from our own address:
a visitor never asks another company for anything."""
import base64, hashlib, re, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KEPT = Path(__file__).resolve().parents[1] / ".fonts"
AGENT = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"}   # with it Google answers with woff2
LETTERS = ("arabic", "latin", "latin-ext")


def get(url):
    """The bytes of an address, kept so that the next build does not ask again."""
    path = KEPT / hashlib.sha256(url.encode()).hexdigest()[:24]
    if not path.is_file():
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as answer:
            body = answer.read()
        KEPT.mkdir(exist_ok=True)
        path.write_bytes(body)
    return path.read_bytes()


def fonts(out, wanted):
    """wanted: {id: "Name:wght@…&family=…"}. Writes fonts/<id>.css, the files and their licenses."""
    folder = out / "fonts"
    folder.mkdir()
    sheets, names = {}, set()
    for id, families in wanted.items():
        css = get("https://fonts.googleapis.com/css2?family=%s&display=swap" % families).decode("utf-8")
        sheets[id] = [face for letters, face in re.findall(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{.*?\})", css, re.S) if letters in LETTERS]
        names |= {f.split(":")[0].replace("+", " ") for f in families.split("&family=")}
        if not sheets[id]:
            raise SystemExit("Google Fonts gave no letters for " + families)
    urls = sorted({u for faces in sheets.values() for face in faces for u in re.findall(r"url\((https:[^)]+)\)", face)})
    # Google writes an address in more than one form, …/x.woff2 or …/l/font?kit=…: the host and the first bytes decide
    if [u for u in urls if not u.startswith("https://fonts.gstatic.com/")]:
        raise SystemExit("a font comes from an unknown host")
    with ThreadPoolExecutor(8) as pool:
        bodies = dict(zip(urls, pool.map(get, urls)))
        texts = list(pool.map(lambda n: get("https://raw.githubusercontent.com/google/fonts/main/ofl/%s/OFL.txt" % n.lower().replace(" ", "")).decode("utf-8"), sorted(names)))
    own = {}
    for url, body in bodies.items():
        if body[:4] != b"wOF2":
            raise SystemExit("not a font: " + url)
        own[url] = hashlib.sha256(body).hexdigest()[:16] + ".woff2"
        (folder / own[url]).write_bytes(body)
    for id, faces in sheets.items():
        css = re.sub(r"url\((https:[^)]+)\)", lambda m: "url(%s)" % own[m.group(1)], "\n".join(faces))
        if "http" in css:
            raise SystemExit("a font of %s still comes from elsewhere" % id)
        (folder / (id + ".css")).write_text(css, encoding="utf-8")
    (folder / "LICENSES.txt").write_text("\n\n".join("%s\n%s\n\n%s" % (n, "=" * len(n), t.strip()) for n, t in zip(sorted(names), texts)) + "\n", encoding="utf-8")
    return len(own)


# The boards of the reference project draw themselves with their own scripts, each in one file. They load nothing from elsewhere.
BOARDS = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; frame-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def write(out, page, site, wanted, more=()):
    count = fonts(out, wanted)
    # Only the scripts of our pages may run: each one is named by its hash.
    texts = [page] + [(out / path.strip("/") / "index.html").read_text(encoding="utf-8") for path in more]
    scripts = " ".join("'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() for s in dict.fromkeys(s for text in texts for s in re.findall(r"<script>(.*?)</script>", text, re.S)))
    policy = "default-src 'none'; script-src %s; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob:; media-src 'self' data: blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" % scripts
    # The fonts keep a day, not a year: for a minute after a deploy Cloudflare still answers from the old version, and a
    # new font is then a 404 that this rule covers too. A browser would keep that 404 as long as it keeps the font.
    # no "no-transform" here: with it Cloudflare sends the page without compression, 2 MB in place of 400 KB
    (out / "_headers").write_text("""/*
  Content-Security-Policy: %s
  Strict-Transport-Security: max-age=31536000
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Cache-Control: public, max-age=0, must-revalidate
/fonts/*.woff2
  ! Cache-Control
  Cache-Control: public, max-age=86400
/library/*
  Access-Control-Allow-Origin: *
/reference/boards/*
  ! Content-Security-Policy
  Content-Security-Policy: %s
/llms.txt
  Content-Type: text/plain; charset=utf-8
""" % (policy, BOARDS), encoding="utf-8")
    (out / "404.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Not found | UIX-Map</title>
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-content:center;justify-items:center;gap:14px;padding:24px;text-align:center;font:18px/1.6 system-ui,sans-serif;background:light-dark(#fbfaff,#0b0720);color:light-dark(#160f3d,#f3f0ff)}h1,p{margin:0}h1{font-size:30px;line-height:1.3}a{color:inherit;font-weight:700;padding:12px;display:inline-block}</style>
<img src="/icon.png" width="112" height="112" alt="UIX-Map"><h1>This page is not on the map</h1><p lang="ar" dir="rtl">هذه الصفحة غير موجودة</p><a href="/">uixmap.com</a></html>
""", encoding="utf-8")
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % "".join("<url><loc>%s%s</loc></url>" % (site, path) for path in ["/", *more]), encoding="utf-8")
    (out / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % site, encoding="utf-8")
    return count
