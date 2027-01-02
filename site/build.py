#!/usr/bin/env python3
"""Joins the library into dist/: one page to look at, and small files that a tool can fetch one by one."""
import base64, hashlib, html.parser, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import pages, sheets
LIB, OUT = ROOT / "library", ROOT / "dist"
VERSION = "library/v1"
MARK = ".uixmap-build"
# Where the plugin lives.
LINKS = {"site": "https://uixmap.com", "github": "https://github.com/Sajadh92/uixmap", "market": "https://claude.ai/plugins/id/5e2e771e-1b68-45c0-a55d-be42d81f4a96%40anthropic-plugin-directory", "install": ["/plugin install uixmap-ui-ux-design-boards"]}
APP_ICONS = "map clock palette external-link plus layout-grid monitor terminal sun moon check copy search menu chevron-right".split()


def read(path):
    return path.read_text(encoding="utf-8")


def option(name, default=None):
    if name not in sys.argv:
        return default
    value = sys.argv[sys.argv.index(name) + 1:][:1]
    if not value or not value[0] or value[0].startswith("--"):
        sys.exit("%s needs a value." % name)
    return value[0]


def rules():
    found = {}
    for path in sorted((ROOT.parent / "plugins/uixmap/data/rules").glob("*.json")):
        if path.name != "index.json":
            for rule in json.loads(read(path)).get("rules", []):
                found[rule["id"]] = rule
    return found


RULES = rules()
OUT = Path(option("--out", OUT))                    # --out DIR: a private copy, so that two people can build at once
ONLINE = "--online" in sys.argv                    # for uixmap.com: with its own fonts, headers and a page for a wrong address
ONLY = option("--only", "").split(",")              # --only 02,03: these group files, by the start of the name


def groups():
    found, seen, wrong = [], set(), []
    for path in sorted((LIB / "parts").glob("*.html")):
        if not path.name.startswith(tuple(ONLY)):
            continue
        source = read(path)
        head = re.match(r"\s*<!--group (\{.*?\})-->", source, re.S)
        if not head:
            wrong.append("%s: no group line" % path.name)
            continue
        group, group["items"] = json.loads(head.group(1)), []
        for attrs, body in re.findall(r"<x-item\s+([^>]*)>(.*?)</x-item>", source, re.S):
            item = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
            for key in ("id", "en", "ar"):
                if not item.get(key):
                    wrong.append("%s: an item has no %s: %s" % (path.name, key, attrs[:60]))
            if item.get("id") in seen:
                wrong.append("%s: %s is used twice" % (path.name, item["id"]))
            seen.add(item.get("id"))
            doc = re.search(r'<x-doc(?:\s+rules="([^"]*)")?>\s*\{\{([^|{}]*)\|([^{}]*)\}\}\s*</x-doc>', body)
            if doc:
                body = body.replace(doc.group(0), "")
                item["rules"], item["use"] = (doc.group(1) or "").split(), {"en": doc.group(2), "ar": doc.group(3)}
                wrong += ["%s: %s names an unknown rule %s" % (path.name, item["id"], r) for r in item["rules"] if r not in RULES]
            else:
                wrong.append("%s: %s has no <x-doc>" % (path.name, item.get("id")))
            item["html"] = re.sub(r"\s*\n\s*", "\n", body).strip()
            item.setdefault("size", "s")
            for id in re.findall(r'\s(?:id|name|for|aria-controls|aria-labelledby|aria-describedby)="([^"]+)"', body):
                if "$id" not in id:
                    wrong.append("%s: %s has an id without $id: %s" % (path.name, item["id"], id))
            group["items"].append(item)
        for kind in ("css", "js"):
            side = path.with_suffix("." + kind)
            group[kind] = read(side) if side.exists() else ""
        group["file"] = path.stem
        found.append(group)
    return found, wrong


def styles():
    found = []
    for path in sorted((LIB / "styles").glob("*.css")):
        source = read(path)
        meta = json.loads(re.match(r"\s*/\*style (\{.*?\})\*/", source, re.S).group(1))
        found.append(dict(meta, css=source))
    order = {i: n for n, i in enumerate("play depth bold fine glass night paper swiss calm pro clean".split())}
    return sorted(found, key=lambda s: (order.get(s["id"], 99), s["id"]))


def scoped(style):
    """A style inside another one (the page wears one, a sample another): each rule stops at the next [data-style]."""
    # Inside @scope the root is only reached as :scope.
    css, frames = re.sub(r"\[data-style=[\"']?%s[\"']?\]" % style["id"], ":scope", style["css"]), []
    while True:                                     # @keyframes may not stand inside @scope everywhere
        at = re.search(r"@keyframes\s+[\w-]+\s*\{", css)
        if not at:
            break
        end, deep = at.end(), 1
        while deep and end < len(css):
            deep += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        frames.append(css[at.start():end])
        css = css[:at.start()] + css[end:]
    return "\n".join(frames) + "\n@scope ([data-style=%s]) to (:scope [data-style]){\n%s\n}" % (style["id"], css)


def picture(name, kind):
    return "data:image/%s;base64,%s" % (kind, base64.b64encode((ROOT / "app/brand" / name).read_bytes()).decode("ascii"))


def plugin():
    """What the home page says about the plugin, counted from the plugin itself."""
    base, subjects = ROOT.parent / "plugins/uixmap", []
    for group in json.loads(read(base / "data/rules/index.json"))["groups"]:
        own = json.loads(read(base / "data/rules" / group["file"]))["rules"]
        subjects.append({"id": group["id"], "en": group["en"], "ar": group["ar"], "n": len(own)})
    for n, one in enumerate(subjects):              # the colours that the subjects have on their own page too
        one.update(a=sheets.colour(n / len(subjects)), b=sheets.colour((n + 1) / len(subjects)))
    return {"version": json.loads(read(base / ".claude-plugin/plugin.json"))["version"], "rules": sum(s["n"] for s in subjects), "subjects": subjects,
            "recipes": json.loads(read(base / "data/recipes/index.json"))["counts"]["recipes"], "agents": len(list((base / "agents").glob("*.md"))),
            "skills": len(list((base / "skills").glob("*/SKILL.md")))}


def llms(about, parts, looks):
    """llms.txt: what a model has to know to use or recommend UIX-Map, with the same numbers as the page."""
    line = lambda s: "- %s (`%s`): %s Fits: %s" % (s["en"], s["id"], s["idea"]["en"], s["fits"]["en"])
    values = dict(about, components=sum(len(g["items"]) for g in parts if g.get("kind") != "model"), screens=sum(len(g["items"]) for g in parts if g.get("kind") == "model"), looks=len(looks), first=looks[0]["id"], **LINKS)
    values["install"] = "\n".join(LINKS["install"])
    values["market"] = "- [Claude Marketplace](%s): install from here, it updates by itself" % LINKS["market"]
    values["styles"] = "\n".join(map(line, looks))
    values["groups"] = "\n".join("- [%s](%s/%s/groups/%s.json): %s" % (g["en"], LINKS["site"], VERSION, g["id"], ", ".join(i["en"].lower() for i in g["items"])) for g in parts)
    values["subject_count"] = len(about["subjects"])
    values["subjects"] = ", ".join("%s (%d)" % (s["en"].lower(), s["n"]) for s in about["subjects"])
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), read(ROOT / "app/llms.txt"))


def main():
    parts, wrong = groups()
    looks = styles()
    every, art = json.loads(read(LIB / "icons.all.json")), json.loads(read(LIB / "art.json"))
    text = "\n".join(i["html"] for g in parts for i in g["items"]) + "".join(g["js"] for g in parts) + read(ROOT / "app/app.js") + read(ROOT / "app/home.js") + read(ROOT / "app/index.html")
    used = set(re.findall(r"""data-i=\\?["']([\w-]+)""", text)) | set(re.findall(r"\bico\('([\w-]+)'", text)) | set(APP_ICONS) | set(re.findall(r"LIB\.ico\('([\w-]+)'", text))
    wrong += ["unknown icon: " + n for n in sorted(used - set(every))]
    wrong += ["unknown drawing: " + n for n in sorted(set(re.findall(r'data-art="([\w-]+)"', text)) - set(art))]
    icons = {n: every[n] for n in sorted(used & set(every))}
    known = {i["id"] for g in parts for i in g["items"]}
    if OUT.exists():
        # Only a folder that this script made may be emptied.
        if not OUT.is_dir() or (any(OUT.iterdir()) and not (OUT / MARK).is_file()):
            sys.exit("%s is not empty and is not a build (it has no %s). Name another folder." % (OUT, MARK))
        for made in [OUT / "index.html", OUT / "icon.png", OUT / "llms.txt", OUT / "robots.txt", OUT / "og.jpg", OUT / "mark.webp", OUT / "_headers", OUT / "404.html", OUT / "sitemap.xml", OUT / MARK]:
            made.unlink(missing_ok=True)
        for made in ("library", "fonts", "privacy", "terms", "components", "reference", "rules", "changes", "upgrade", "ar"):
            shutil.rmtree(OUT / made, ignore_errors=True)
    (OUT / VERSION).mkdir(parents=True)
    (OUT / MARK).write_text("Made by site/build.py, which replaces what it made here.\n", encoding="utf-8")
    slim = [{k: v for k, v in g.items() if k not in ("css", "js", "file")} for g in parts]
    about, faq = plugin(), json.loads(read(ROOT / "app/faq.json"))
    shown = {r for g in parts for i in g["items"] for r in i.get("rules", [])}
    data = {"links": LINKS, "fonts": "fonts/" if ONLINE else "", "plugin": about, "shots": sheets.shots(["index", "design-system", "page-phone", "page-cards-dark", "page-table"]) if ONLINE else [], "faq": faq, "groups": slim, "styles": [{k: v for k, v in s.items() if k != "css"} for s in looks], "icons": icons, "art": art,
            "rules": {r: {k: RULES[r].get(k, "") for k in ("en", "ar", "why", "why_ar")} for r in sorted(shown) if r in RULES}}
    page = read(ROOT / "app/index.html")
    if ONLINE:
        page = re.sub(r'<link rel="preconnect"[^>]*>', "", page)
    page = page.replace("<!--STRUCTURED-->", "".join('<script type="application/ld+json">%s</script>' % json.dumps(d, ensure_ascii=False).replace("</", "<\\/") for d in pages.structured(LINKS, about, faq)))
    css = "\n".join([read(LIB / "base.css")] + [g["css"] for g in parts] + [scoped(s) for s in looks])
    js = "\n".join([read(LIB / "library.js")] + [";(()=>{%s\n})();" % g["js"] for g in parts if g["js"]])
    logo = '[data-style]{--mark:url("%s")}[data-style=home]{--logo:url("%s")}' % (picture("mark.webp", "webp"), picture("logo.webp", "webp"))
    home = scoped({"id": "home", "css": read(ROOT / "app/home.css")})
    for mark, value in (("/*FAVICON*/", picture("favicon.png", "png")), ("/*HOME_CSS*/", home), ("/*PAPER_CSS*/", "@layer parts{%s}" % read(ROOT / "app/paper.css")), ("/*PAPER_JS*/", read(ROOT / "app/turn.js") + read(ROOT / "app/paper.js")), ("/*HOME_JS*/", read(ROOT / "app/home.js")), ("/*APP_CSS*/", read(ROOT / "app/app.css") + logo), ("/*LIB_CSS*/", css), ("/*DATA*/", "window.UIXMAP=" + json.dumps(data, ensure_ascii=False).replace("</", "<\\/")),
                        ("/*LIB_JS*/", js.replace("</script", "<\\/script")), ("/*APP_JS*/", read(ROOT / "app/app.js"))):
        page = page.replace(mark, value)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    shutil.copyfile(ROOT / "app/brand/icon.png", OUT / "icon.png")
    shutil.copyfile(ROOT / "app/brand/og.jpg", OUT / "og.jpg")
    (OUT / "llms.txt").write_text(llms(about, parts, looks), encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    if ONLINE:
        import online
        own = dict({s["id"]: s["fonts"] for s in looks}, home=re.search(r"HOME_FONT = \{ id: 'home', fonts: '([^']+)'", read(ROOT / "app/app.js")).group(1))
        print("%d font files" % online.write(OUT, page, LINKS["site"], own, pages.write(OUT, LINKS, slim, looks)))
    # The files for tools: a list with hashes, then each group and each style alone.
    files = {"base.css": read(LIB / "base.css"), "library.js": read(LIB / "library.js"), "art.json": json.dumps(art),
             "icons.json": json.dumps(icons), "README.md": read(LIB / "README.md"), "LICENSE-icons.txt": read(LIB / "icons.LICENSE"), "FONTS.md": read(LIB / "FONTS.md")}
    for s in looks:
        files["styles/%s.css" % s["id"]] = s["css"]
    for g in parts:
        files["groups/%s.json" % g["id"]] = json.dumps({k: v for k, v in g.items() if k != "file"}, ensure_ascii=False, indent=1)
    for name, body in files.items():
        path = OUT / VERSION / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    listing = {"v": 1, "styles": data["styles"], "groups": [{**{k: g[k] for k in ("id", "en", "ar")}, "items": [{k: i[k] for k in ("id", "en", "ar")} for i in g["items"]]} for g in slim],
               "files": {n: hashlib.sha256(b.encode("utf-8")).hexdigest() for n, b in files.items()}}
    (OUT / VERSION / "index.json").write_text(json.dumps(listing, ensure_ascii=False, indent=1), encoding="utf-8")
    for line in wrong:
        print("WRONG", line)
    print("%d groups, %d components, %d styles, %d icons, page %d KB" % (len(parts), len(known), len(looks), len(icons), len(page) // 1024))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
