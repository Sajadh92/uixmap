#!/usr/bin/env python3
"""A new style or a new component for the library: make the first file of a style, then check it.

    python3 site/tools/style.py new <id>              writes site/library/styles/<id>.css to fill in
    python3 site/tools/style.py check <id> | --all    says what must change; ends with 0 only when nothing must
    python3 site/tools/style.py files <path> ...      are these the only files that a new style may touch?
    python3 site/tools/style.py component [<ref>]     are the components that are new since <ref> (origin/main) there for every style?

A style dresses the components that exist: it adds no class, no file, no script and no picture.
A component belongs to every style or to none: one that only its own style knows is refused."""
import json, math, re, subprocess, sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "library"
ID = re.compile(r"[a-z][a-z0-9]{2,19}\Z")
META = re.compile(r"\s*/\*style (\{.*?\})\*/", re.S)
# What a style has to rebuild, each named by the classes that carry it. Colour alone is a theme, not a style.
PARTS = {"button": "btn btn--main btn--ghost btn--line", "field": "ctl", "check and radio": "check radio", "switch": "switch", "slider": "range", "card": "card is-link cho-card",
         "row of a menu": "item", "badge": "badge", "chip": "chip", "message": "note ms-toast", "tabs": "tab tab-line tab-box tab-pills", "segments": "cho-seg src-seg num-seg nav-seg tb-seg",
         "table": "tb", "calendar": "cal-day cal-grid", "steps": "st-dot st-row frm-dot", "meter and loader": "meter spin", "floating panel": "pop dlg", "the site itself": "g-top g-side g-look g-name"}
NEEDED = 14
PAIRS = [(ink, ground, 4.5) for ink in ("ink", "ink-2") for ground in ("page", "surface", "raised", "sunken")] + [
    ("ink-3", "page", 4.5), ("ink-3", "surface", 4.5), ("accent-ink", "accent", 4.5), ("accent-text", "surface", 4.5), ("accent-text", "accent-soft", 4.5), ("second-ink", "second", 4.5), ("bad-ink", "bad", 4.5),
    ("ok", "ok-soft", 4.5), ("warn", "warn-soft", 4.5), ("bad", "bad-soft", 4.5), ("info", "info-soft", 4.5), ("bad", "surface", 4.5),
    ("line-strong", "surface", 3), ("accent", "surface", 3), ("focus", "page", 3), ("focus", "surface", 3)]
FLOORS = {"h-control": 36, "h-sm": 30, "fs-md": 14, "fs-sm": 13, "fs-xs": 12}
# What changes how a part is built, and not only its colour.
SHAPE = re.compile(r"(?:border(?!.*color)[\w-]*|box-shadow|filter|clip-path|mask[\w-]*|padding[\w-]*|margin[\w-]*|gap|(?:min-|max-)?(?:inline|block)-size|width|height|inset[\w-]*|outline(?!.*color)[\w-]*|background-(?:image|size|position)|font(?:-size|-weight|-family|-style)?|text-(?:decoration|transform)[\w-]*|letter-spacing|translate|scale|rotate|transform|stroke-width|corner-shape|display|grid[\w-]*|flex[\w-]*)\Z")
START = """/*style {"id":"%(id)s","en":"","ar":"","idea":{"en":"","ar":""},"fits":{"en":"","ar":""},"fonts":"","light":true}*/
/* The laws of this style, two or three, each one a sentence: what an edge means, what a shadow means, how a chosen thing looks. */
@layer style{
[data-style=%(id)s]{
%(vars)s}
[data-style=%(id)s][data-mode=dark]{
%(dark)s}

[data-style=%(id)s]{
/* the button */
/* the field */
/* check, radio, switch, slider */
/* joined choices, chips, tabs */
/* cards, floating panels, rows of a menu */
/* badges and messages */
/* tables, calendar, steps, meter, loader */
/* the site: .g-top .g-side .g-look .g-name */
}
/* the scroll bar */
[data-style=%(id)s]{--sb:14px;--sb-ink:;--sb-hot:;--sb-gap:;--sb-r:}
}
"""


def read(path):
    return path.read_text(encoding="utf-8")


def bare(css):
    return re.sub(r"/\*.*?\*/", " ", css, flags=re.S)


def blocks(css):
    """Each (selector, its own declarations, the at-rules round it), nesting followed."""
    found, stack, text, i, quote = [], [], "", 0, ""
    for c in bare(css):
        if quote:
            text += c
            quote = "" if c == quote else quote
        elif c in "\"'":
            quote, text = c, text + c
        elif c == "{":
            at = text.rfind(";") + 1
            if stack:
                stack[-1][1].append(text[:at])
            else:
                at = max(at, 0)
            stack.append([text[at:].strip(), []])
            text = ""
        elif c == "}":
            if not stack:
                raise ValueError("a } too many")
            stack[-1][1].append(text)
            name, own = stack.pop()
            found.append((name, ";".join(own), [s[0] for s in stack]))
            text = ""
        else:
            text += c
    if stack or quote:
        raise ValueError("a { or a quote is not closed: %s" % (stack[-1][0][:60] if stack else ""))
    return found


def apart(name):
    """a,b:is(c,d) is two selectors."""
    found, deep = [""], 0
    for c in name:
        deep += {"(": 1, "[": 1, ")": -1, "]": -1}.get(c, 0)
        if c == "," and not deep:
            found.append("")
        else:
            found[-1] += c
    return found


def variables(css, test):
    found = {}
    for name, own, _ in blocks(css):
        if test(name):
            found.update((k, v.strip()) for k, v in re.findall(r"--([\w-]+)\s*:([^;]*)", own))
    return found


def rgb(text, under=None):
    """#hex or rgb(); a see-through colour is laid on the one under it."""
    text = (text or "").strip()
    hit = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", text)
    if hit:
        raw = hit.group(1) if len(hit.group(1)) == 6 else "".join(c * 2 for c in hit.group(1))
        return [int(raw[n:n + 2], 16) for n in (0, 2, 4)]
    hit = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:\s*[/,]\s*([\d.]+)(%?))?\s*\)", text)
    if not hit:
        return None
    seen = 1 if hit.group(4) is None else float(hit.group(4)) / (100 if hit.group(5) else 1)
    if seen < 1 and not under:
        return None
    return [min(255, float(v)) * seen + (0 if seen >= 1 else u * (1 - seen)) for v, u in zip(hit.groups()[:3], under or (0, 0, 0))]


def colour(text, under=None):
    raw = rgb(text, under)
    return raw and [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (c / 255 for c in raw)]


def contrast(a, b):
    a, b = sorted(.2126 * c[0] + .7152 * c[1] + .0722 * c[2] for c in (a, b))
    return (b + .05) / (a + .05)


def lab(c):
    l, m, s = [abs(sum(k * v for k, v in zip(row, c))) ** (1 / 3) for row in ((.4122214708, .5363325363, .0514459929), (.2119034982, .6806995451, .1073969566), (.0883024619, .2817188376, .6299787005))]
    return [.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s]


def far(a, b):
    a, b = colour(a), colour(b)
    return 1 if not a or not b else math.dist(lab(a), lab(b))


def look(id):
    css = read(LIB / "styles" / (id + ".css"))
    hit = META.match(css)
    meta = json.loads(hit.group(1)) if hit else {}
    root = re.compile(r"\[data-style=[\"']?%s[\"']?\]\Z" % re.escape(id))
    dark = re.compile(r"\[data-style=[\"']?%s[\"']?\]\[data-mode=[\"']?dark[\"']?\]\Z" % re.escape(id))
    return css, meta, variables(css, root.match), variables(css, dark.match)


def base():
    css = read(LIB / "base.css")
    light = variables(css, lambda s: s == "[data-style]")
    return light, [k for k, v in light.items() if colour(v)]


def check(id):
    """(what must change, what a person should look at)"""
    must, see = [], []
    path = LIB / "styles" / (id + ".css")
    if not ID.match(id):
        return ["the id is 3 to 20 small Latin letters or digits, a letter first"], see
    if not path.is_file():
        return ["there is no %s" % path], see
    try:
        css, meta, light, dark = look(id)
        found = blocks(css)
    except (ValueError, UnicodeDecodeError) as wrong:
        return ["the file cannot be read: %s" % wrong], see
    code, others = bare(css), [look(p.stem) for p in sorted((LIB / "styles").glob("*.css")) if p.stem != id]

    # the first line
    if meta.get("id") != id:
        must.append("the first line must hold /*style {…}*/ with the id %s" % id)
    for key in ("en", "ar"):
        for name, text in ((key, meta.get(key)), ("idea." + key, (meta.get("idea") or {}).get(key)), ("fits." + key, (meta.get("fits") or {}).get(key))):
            if not isinstance(text, str) or not text.strip():
                must.append("the first line has no %s" % name)
            elif bool(re.search(r"[\u0600-\u06ff]", text)) != (key == "ar"):
                must.append("%s is not written in its language" % name)
            elif len(text) > (14 if name == key else 220):
                must.append("%s is too long" % name)
    for other in others:
        for key in ("en", "ar"):
            if meta.get(key) and meta[key].strip().lower() == other[1].get(key, "").lower():
                must.append("%s is already the name of another style" % meta[key])

    if re.search(r"[<>{}`]|https?:", " ".join(str(meta.get(k, "")) for k in ("en", "ar")) + "".join(str(v) for k in ("idea", "fits") for v in (meta.get(k) or {}).values())):
        must.append("the first line holds plain words only: no code and no address")
    if len(css.encode("utf-8")) > 80000:
        must.append("the file has %d KB, a style needs less than 80" % (len(css.encode("utf-8")) // 1000))

    # fonts
    fonts = str(meta.get("fonts") or "")
    families = [f.split(":")[0].replace("+", " ") for f in fonts.split("&family=")] if fonts else []
    if not re.fullmatch(r"[A-Z][\w+]*(:wght@[\d.;]+)?(&family=[A-Z][\w+]*(:wght@[\d.;]+)?)*", fonts):
        must.append("fonts must be Google Fonts families: Name+Name:wght@400..700, more of them after &family=")
    if len(families) > 2:
        must.append("%d font families are loaded, two at most" % len(families))
    named = read(LIB / "FONTS.md").replace("\n", " ")
    must += ["%s is not in library/FONTS.md: add it there, after you have read that its license is OFL 1.1" % f for f in families if f not in named]
    must += ["%s is loaded and no --font variable names it" % f for f in families if f not in code]

    # variables
    every, colours = base()
    must += ["--%s is not set" % k for k in every if k not in light and not k.startswith(("sb", "screen", "track", "font-mono"))]
    must += ["--%s has no value for the dark theme" % k for k in colours if k not in dark and not k.startswith(("sb", "screen", "track"))]
    if not any(k.startswith("sb") for k in light):
        must.append("the scroll bar is not designed: set --sb, --sb-ink, --sb-hot, --sb-gap, --sb-r")
    must += ["--%s is empty" % k for part in (light, dark) for k, v in part.items() if not v]
    for theme, values in (("light", light), ("dark", dict(light, **dark))):
        blind = []
        for ink, ground, least in PAIRS:
            under = rgb(values.get("page"))
            a, b = colour(values.get(ink), under), colour(values.get(ground), under)
            if a and b:
                if contrast(a, b) < least:
                    must.append("%s: --%s on --%s has %.2f, it needs %s" % (theme, ink, ground, contrast(a, b), least))
            elif values.get(ink) and values.get(ground):
                blind.append("--%s on --%s" % (ink, ground))
        if blind:
            must.append("%s: these cannot be measured, write both as #hex or rgb(): %s" % (theme, ", ".join(blind)))
    for name, least in FLOORS.items():
        for value in dict.fromkeys(v[name] for v in (light, dark) if v.get(name)):
            size = re.fullmatch(r"([\d.]+)px", value)
            if not size or float(size.group(1)) < least:
                must.append("--%s is %s: write it in px, at least %d" % (name, value, least))

    # only this style, only what exists
    root = re.compile(r"\[data-style=[\"']?%s[\"']?\]" % re.escape(id))
    if [n for n, _, r in found if not r and n != "@layer style" and not n.startswith("@keyframes")]:
        must.append("everything stands inside one @layer style{…}")
    for name, own, round_ in found:
        if name.startswith("@") or any(r.startswith("@keyframes") for r in round_):
            if name.startswith(("@import", "@font-face", "@layer")) and name != "@layer style":
                must.append("%s is not allowed" % name[:40])
            continue
        outer = any(root.match(r) for r in round_)
        for one in apart(name):
            one = one.strip()
            if not outer and not root.match(one):
                must.append("this rule does not start with [data-style=%s]: %s" % (id, one[:70]))
            if re.search(r"\[(dir|data-mode)=[^\]]*\]\s", one) and not root.match(one) and "&" not in one:
                must.append("this rule never works inside the page, write [data-style=%s]:dir(rtl) or [data-style=%s][data-mode=dark] in front: %s" % (id, id, one[:70]))
            whole = one[root.match(one).end():].rstrip() if root.match(one) else one[1:].rstrip() if outer and one.startswith("&") else "x"
            if not re.match(r"\[data-mode=[\"']?dark[\"']?\]\Z", whole) and re.fullmatch(r"(?:\[[^\]]*\]|::?[\w-]+(?:\((?:[^()]|\([^()]*\))*\))?)+", whole):
                again = [v for v in re.findall(r"--([\w-]+)\s*:", own) if v in FLOORS or v in {k for pair in PAIRS for k in pair[:2]}]
                if again:
                    must.append("--%s is set again for the whole page, where nobody measures it: %s" % (again[0], one[:70]))
        plain = re.sub(r'"[^"]*"', "", name)
        if re.search(r"#[a-zA-Z]", plain):
            must.append("a rule names an #id: %s" % name[:70])
        if re.search(root.pattern + r"(?:\[[^\]]*\]|:[\w-]+(?:\([^)]*\))?)*\s*[~+]", name) or outer and re.match(r"\s*(?:&\s*)?[~+]", plain):
            must.append("a rule reaches what stands beside the style: %s" % name[:70])
        for other in re.findall(r"\[data-style=[\"']?([\w-]+)", name):
            if other != id:
                must.append("a rule names another style: %s" % other)
    known = set(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", bare(read(LIB / "base.css")) + "".join(bare(read(p)) for p in (LIB / "parts").glob("*.css")) + "".join(bare(read(p)) for p in (LIB.parent / "app").glob("*.css"))))
    known |= {c for p in (LIB / "parts").glob("*.html") for text in re.findall(r'class="([^"]*)"', read(p)) for c in text.split()} | set(re.findall(r"[\w-]+", read(LIB.parent / "app/app.js") + read(LIB / "library.js") + "".join(read(p) for p in (LIB / "parts").glob("*.js"))))
    used = {c for name, _, r in found if not name.startswith("@") and not any(x.startswith("@keyframes") for x in r) for c in re.findall(r"\.(-?[a-zA-Z_][\w-]*)", re.sub(r'"[^"]*"', "", name))}
    must += ["no component has the class .%s: a style dresses what exists. A new component comes first, for every style" % c for c in sorted(used - known)]

    # what must not stand in it: read as the browser reads it, without escapes and in small letters
    said = re.sub(r"\\([0-9a-fA-F]{1,6})\s?", lambda m: chr(min(int(m.group(1), 16), 0x10ffff)), code)
    said = re.sub(r"\\(.)", r"\1", said).lower()
    for pattern, why in ((r"url\(\s*(?!['\"]?data:image/svg\+xml)", "url(…) loads a file: draw with gradients, or with a small data:image/svg+xml"), (r"@import", "@import loads a file"), (r"image-set\(|\bsrc\(|cross-fade\(|\belement\(", "image-set() and src() load a file"), (r"https?://(?!www\.w3\.org)|[\"'(]\s*//", "an address on the network"), (r"javascript:|expression\(|</", "code"),
                         (r"(?:margin|padding|border)-(?:left|right)\b|[;{\s](?:left|right)\s*:|text-align\s*:\s*(?:left|right)|float\s*:", "left and right do not turn in Arabic: use inline-start and inline-end"), (r"position\s*:\s*fixed", "position:fixed leaves the cell of the component"), (r"(?<![\w-])(?:position|text-align|float|user-select)\s*:[^;}]*var\(", "position, text-align, float and user-select take a plain value, no variable"),
                         (r"user-select\s*:\s*none\s*[;}]", "text that people cannot mark"), (r"outline\s*:\s*(?:none|0)\s*!important", "the focus ring is removed for all")):
        if re.search(pattern, said):
            must.append("not allowed: %s" % why)
    for text in re.findall(r"(?<![\w-])content\s*:\s*([^;}]*)", code):
        if re.search(r"[A-Za-z\u0600-\u06ff]{2,}", re.sub(r"(counter|attr|var)\([^)]*\)|none|normal|\\[0-9a-fA-F]+", "", text)):
            must.append("words inside content: cannot be translated: %s" % text[:40])
    for name, own, _ in found:
        if "infinite" in own and not re.search(r"\.(spin|sk|ld-|ms-|med-|btn|bg-|up-)", name):
            see.append("it moves for ever: %s" % name[:60])

    # a style of its own
    shaped = set()   # the classes whose rule changes more than a colour
    for name, own, round_ in found:
        if any((SHAPE.match(p) or p[2:] in every and not colour(every[p[2:]]) or p == "background" and "gradient" in v) and v.strip() not in ("inherit", "initial", "unset", "revert", "auto", "normal") for p, v in re.findall(r"(?:^|;)\s*([\w-]+)\s*:([^;]*)", own)):
            shaped |= {c for n in [name] + round_ if not n.startswith("@") for c in re.findall(r"\.(-?[a-zA-Z_][\w-]*)", n)}
    done = [part for part, names in PARTS.items() if shaped & set(names.split())]
    if len(done) < NEEDED:
        must.append("it rebuilds %d of %d parts, at least %d are needed: with new colours alone it is a theme. Missing: %s" % (len(done), len(PARTS), NEEDED, ", ".join(p for p in PARTS if p not in done)))
    for other in others:
        same = [k for k in ("page", "accent", "ink") if far(light.get(k), other[2].get(k)) < .06]
        font = light.get("font-head", "").startswith("var(") and light.get("font") == other[2].get("font")
        if len(same) == 3 and font:
            must.append("it is too close to %s: the same ground, ink, main colour and font" % other[1]["en"])
        elif len(same) == 3:
            see.append("its ground, ink and main colour are close to %s: what else tells them apart?" % other[1]["en"])
    return must, see


def new(id):
    path = LIB / "styles" / (id + ".css")
    if not ID.match(id) or path.exists():
        sys.exit("Take another id: 3 to 20 small Latin letters or digits, a letter first, not used yet.")
    every, colours = base()
    kept = [(k, v) for k, v in every.items() if not k.startswith(("sb", "screen", "track"))]
    path.write_text(START % {"id": id, "vars": "".join("  --%s:%s;\n" % (k, "" if k in colours or k == "font" else v) for k, v in kept), "dark": "".join("  --%s:;\n" % k for k, _ in kept if k in colours)}, encoding="utf-8")
    print("Written: %s\nFill it in, then: python3 site/tools/style.py check %s" % (path, id))


def files(paths):
    styles = [m.group(1) for m in (re.fullmatch(r"site/library/styles/([^/]+)\.css", p) for p in paths) if m]
    extra = [p for p in paths if not re.fullmatch(r"site/library/styles/[^/]+\.css|site/library/FONTS\.md", p)]
    if len(styles) != 1 or extra:
        print("One new style is one file, site/library/styles/<id>.css, and a word in site/library/FONTS.md when its font is new.")
        for p in extra:
            print("  not part of a style:", p)
        return 1
    return 0


CLASS = r"\.(-?[a-zA-Z_][\w-]*)"


def classes(files):
    """Every class that the groups hold, in their markup and in their CSS."""
    found = set()
    for name, text in files.items():
        if name.startswith("parts/") and name.endswith(".html"):
            found |= {c for value in re.findall(r'class="([^"]*)"', text) for c in value.split()}
        elif name.startswith("parts/") and name.endswith(".css"):
            found |= {c for selector, _, _ in blocks(text) if not selector.startswith("@") for c in re.findall(CLASS, selector)}
    return found


def components(files):
    return {id for name, text in files.items() if name.startswith("parts/") and name.endswith(".html") for id in re.findall(r'<x-item\s[^>]*?\bid="([^"]+)"', text)}


def component(old, now):
    """(the new components, what must change). Both sides: {"parts/01-buttons.css": its text, …}, seen from site/library."""
    must, fresh, kept = [], sorted(components(now) - components(old)), classes(old) | set(re.findall(CLASS, bare(now.get("base.css", ""))))
    looks = lambda files: {n[7:-4]: t for n, t in files.items() if n.startswith("styles/") and n.endswith(".css")}
    styles, added = looks(now), classes(now) - kept
    must += ["%s was here and is gone: a component is never removed on the way" % id for id in sorted(components(old) - components(now))]
    if fresh and set(styles) - set(looks(old)):
        must.append("a new style and a new component come in two pull requests, the component first")
    changed = [id for id in sorted(styles) if styles[id] != old.get("styles/%s.css" % id)]
    if fresh and changed and len(changed) < len(styles):
        must.append("a new component comes with a change in only some styles. Change every style, or none. Missing: %s" % ", ".join(id for id in sorted(styles) if id not in changed))
    own_vars = {id: set(re.findall(r"--([\w-]+)\s*:", bare(css))) for id, css in styles.items()}
    shared = {v for n, text in now.items() if not n.startswith("styles/") for v in re.findall(r"--([\w-]+)\s*:", bare(text))}
    used = {id: {c for name, _, _ in blocks(css) if not name.startswith("@") for c in re.findall(CLASS, name)} for id, css in styles.items()}
    for c in sorted(added):
        having = [id for id in sorted(styles) if c in used[id]]
        if having and len(having) < len(styles):
            must.append(".%s is dressed only in %s. Dress it in every style, or in none, so that the shared classes and variables do it. Missing: %s" % (c, ", ".join(having), ", ".join(id for id in sorted(styles) if id not in having)))
    for name, text in now.items():
        if not name.startswith("parts/") or text == old.get(name):
            continue
        if name.endswith(".css"):
            if "[data-style=" in bare(text) and "[data-style=" not in bare(old.get(name, "")):
                must.append("%s names one style: a group is written for all of them" % name)
            before, was = {(n, o.strip()) for n, o, _ in blocks(old.get(name, ""))}, {}
            for n, o, _ in blocks(old.get(name, "")):
                was[n] = was.get(n, "") + ";" + o
            for selector, own, _ in blocks(text):
                if (selector, own.strip()) in before or not own.strip():
                    continue
                new_in = lambda pattern: set(re.findall(pattern, own)) - set(re.findall(pattern, was.get(selector, "")))   # an old rule is not judged for what it held before
                for v in sorted(new_in(r"var\(\s*--([\w-]+)") - shared):
                    having = [id for id in sorted(styles) if v in own_vars[id]]
                    if having and len(having) < len(styles):
                        must.append("--%s is set only in %s, so %s is not the same thing in every style" % (v, ", ".join(having), selector[:60]))
                if new_in(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|oklch|oklab|lch|lab|color)\([^)]*\)"):
                    must.append("%s has a colour of its own, which no style can change. Use a variable: %s" % (name, selector[:70]))
                if new_in(r"(?:margin|padding|border)-(?:left|right)\b|(?:^|[;\s])(?:left|right)\s*:|text-align\s*:\s*(?:left|right)"):
                    must.append("%s uses left or right, which do not turn in Arabic: %s" % (name, selector[:70]))
        elif name.endswith(".html"):
            for id, body in re.findall(r'<x-item\s[^>]*?\bid="([^"]+)"[^>]*>(.*?)</x-item>', text, re.S):
                if id in fresh and re.search(r'\bdata-style=|<style|<script|\son\w+=|#[0-9a-fA-F]{6}\b', body):
                    must.append("%s holds a style, a script or a colour of its own" % id)
    return fresh, list(dict.fromkeys(must))


def before(ref):
    """site/library as it is at a git ref."""
    git = lambda *a: subprocess.run(["git", "-C", str(LIB)] + list(a), capture_output=True, text=True, encoding="utf-8")
    names = git("ls-tree", "-r", "--name-only", ref, ".")
    if names.returncode or not names.stdout.strip():
        sys.exit("git does not know site/library at %s: %s" % (ref, names.stderr.strip()))
    return {n: git("show", "%s:./%s" % (ref, n)).stdout for n in names.stdout.split() if n.endswith((".css", ".html"))}


def main(args):
    if args[:1] == ["new"] and len(args) == 2:
        return new(args[1])
    if args[:1] == ["files"] and len(args) > 1:
        return files(args[1:])
    if args[:1] == ["component"] and len(args) < 3 and not (args[1:] or [""])[0].startswith("-"):
        fresh, must = component(before((args[1:] or ["origin/main"])[0]), {p.relative_to(LIB).as_posix(): read(p) for p in LIB.rglob("*") if p.suffix in (".css", ".html")})
        print("New components: %s" % (", ".join(fresh) or "none") + "".join("\n  MUST  " + m for m in must))
        return 1 if must else 0
    if args[:1] != ["check"] or len(args) != 2:
        sys.exit(__doc__)
    bad = 0
    for id in [p.stem for p in sorted((LIB / "styles").glob("*.css"))] if args[1] == "--all" else [args[1]]:
        must, see = check(id)
        must, see = list(dict.fromkeys(must)), list(dict.fromkeys(see))
        print("%s: %s" % (id, "%d to change" % len(must) if must else "accepted by the script"))
        print("".join("  MUST  %s\n" % m for m in must) + "".join("  LOOK  %s\n" % s for s in see), end="")
        bad += bool(must)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
