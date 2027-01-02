#!/usr/bin/env python3
"""Writes plugins/uixmap/data/styles/<id>.json: how one finished screen looks in each style, as text. questions.py draws it on the
questions board, so the owner sees every style without a network, and the plugin ships no picture files (Claude Marketplace, 2027-01-02).

  python3 site/build.py && python3 site/tools/looks.py     after a style is added or changed: then look at every one

Needs Playwright with Chromium, `pip install fonttools`, and the network for the fonts.
"""
import io, json, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

SITE = Path(__file__).resolve().parent.parent
OUT = SITE.parent / "plugins/uixmap/data/styles"


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl"}), timeout=60) as reply:   # an unknown reader gets TTF
        return reply.read()


def letters(family, weight, text):
    """The outline of each letter, 100 units high, and how far it moves the next one. None for a font made of dots: it is too heavy."""
    base = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(family)
    for address in (base + ":wght@%d" % weight, base):
        try:
            css = get(address + "&text=" + urllib.parse.quote(text)).decode()
            break
        except urllib.error.HTTPError:
            continue
    font = TTFont(io.BytesIO(get(re.search(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css).group(1))))
    glyphs, cmap, size, found = font.getGlyphSet(), font.getBestCmap(), 100 / font["head"].unitsPerEm, {}
    for char in sorted(set(text)):
        pen = SVGPathPen(glyphs, ntos=lambda n: "%d" % round(n))
        glyphs[cmap[ord(char)]].draw(TransformPen(pen, Transform(size, 0, 0, -size, 0, 0)))
        found[char] = [round(glyphs[cmap[ord(char)]].width * size, 1), pen.getCommands()]
    return found if sum(len(path) for _, path in found.values()) < 20000 else None


def short(css):
    css = re.sub(r"rgb\((\d+), (\d+), (\d+)\)", lambda m: "#%02x%02x%02x" % tuple(map(int, m.groups())), css)
    sides = re.search(r"border-top:([^;]+);border-right:\1;border-bottom:\1;border-left:\1(?=;|$)", css)
    return css.replace(sides.group(0), "border:" + sides.group(1)) if sides else css


def main():
    raw = json.loads(subprocess.run(["node", str(SITE / "tools/looks.js")], stdout=subprocess.PIPE, check=True).stdout)
    icons, styles = [], {}
    at = lambda rows, value: rows.index(value) if value in rows else rows.append(value) or len(rows) - 1
    colour = short
    for name, one in raw.items():
        looks, fonts = [], []
        kind = lambda family: "serif" if re.search(r"(?<!sans-)serif$", family) else "monospace" if family.endswith("monospace") else "sans-serif"
        x, y, w, h, _, ink, size, weight, family, slant, _ = one["heads"][0]
        styles[name] = {          # a line of 1 px on the page is lost when the drawing is made small
            "page": [re.sub(r"(\)|#\w{6}) 1px", r"\1 2px", short(css)) for css in dict.fromkeys(one["page"])], "boxes": [box[:4] + [at(looks, short(box[4]))] for box in one["boxes"]], "looks": looks,
            "words": [[x, round(y + h / 2 + s * .34), w, text, at(fonts, [colour(c), round(s), wt, kind(f)])] for x, y, w, h, text, c, s, wt, f, *_ in one["words"]], "fonts": fonts,
            "icons": [[x, y, w, colour(c), stroke, at(icons, body)] for x, y, w, c, stroke, body in one["icons"] if body],
            "head": {"ink": colour(ink), "size": size, "slant": slant != "normal", "font": [weight, kind(family)], "lines": [[x, round(y + h / 2 + size * .34), w, text] for x, y, w, h, text, *_ in one["heads"]],
                     "letters": letters(family.split(",")[0].strip('" '), weight, "".join(row[4] for row in one["heads"]).replace(" ", "") + " ")}}
    write = lambda name, one: (OUT / (name + ".json")).write_text("{\n%s\n}\n" % ",\n".join("%s:%s" % (json.dumps(k), json.dumps(v, ensure_ascii=False, separators=(",", ":"))) for k, v in one.items()), encoding="utf-8")
    for old in OUT.glob("*.json"):
        old.unlink()
    write("icons", {"v": 1, "size": [1200, 750], "icons": icons})
    for name, one in styles.items():
        write(name, one)
    print("%d styles, %d KB" % (len(styles), sum(p.stat().st_size for p in OUT.glob("*.json")) // 1024))


if __name__ == "__main__":
    main()
