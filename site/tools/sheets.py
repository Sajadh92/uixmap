"""The pages of the site that lie on a folded sheet: the rules, the whole project and what is new. Each one stands at two addresses,
/rules/ in English and /ar/rules/ in Arabic. Every number, name and rule comes from the plugin itself."""
import html, json, os, re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP, DATA = ROOT / "site/app", ROOT / "plugins/uixmap/data"
# The colours of the subjects, in the order of the mark. White words keep 4.5 to 1 on each of them.
RUN = "#06688d #0a5bb8 #2f3fe0 #5a2be0 #8a1fd6 #b0189f #c81a56 #b23a0a".split()
LANGS = ("en", "ar")
esc = lambda s: html.escape(s, quote=True)
read = lambda path: json.loads(path.read_text(encoding="utf-8"))


def colour(at):
    """The colour of the run at this place, 0 to 1."""
    at = max(0, min(1, at)) * (len(RUN) - 1)
    a, b = RUN[int(at)], RUN[min(int(at) + 1, len(RUN) - 1)]
    return "#" + "".join("%02x" % round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * (at % 1)) for i in (1, 3, 5))


def icon(name, kind=""):
    return '<span class="ico %s" aria-hidden="true"><svg viewBox="0 0 24 24">%s</svg></span>' % (kind, ICONS[name])


ICONS = read(ROOT / "site/library/icons.all.json")


def subjects():
    """Every subject with its rules and its two colours."""
    groups = read(DATA / "rules/index.json")["groups"]
    return [dict(g, rules=read(DATA / "rules" / g["file"])["rules"], a=colour(n / len(groups)), b=colour((n + 1) / len(groups))) for n, g in enumerate(groups)]


def facets():
    return {f["key"]: dict(f, names={t["key"]: t for t in f["tags"]}) for f in read(DATA / "tags.json")["facets"]}


WORDS = {
    "en": {"title": "Every rule behind a board", "about": "All %d design rules of UIX-Map in %d subjects, each with its reason: search them, or filter by subject, strength and kind of product.",
           "lead": "%d rules in %d subjects, in our own words, each with its reason. A project uses only those that fit it. Press a subject on the sheet, or search.",
           "subjects": "Subjects", "unfold": "Unfold the whole sheet", "refold": "Fold the sheet", "search": "Search the rules", "wipe": "Empty the search", "filters": "Filters", "strength": "Strength", "all": "All",
           "core": "Core", "guard": "Safety", "recommended": "Recommended", "optional": "Optional", "part": "Part of the interface", "every": "Every part", "fits": "Made for", "any": "Any product",
           "way": "How this row chooses", "one": "One choice", "many": "Several choices", "clear": "Clear all", "remove": "Remove", "none": "No rule has all of this", "none2": "Take one filter away, or try a shorter word.",
           "open": "Open all subjects", "shut": "Close all subjects", "eg": "Example:", "only": "Used only for:",
           "js": {"one": "1 rule", "few": "{n} rules", "many": "{n} rules", "of": "{a} of {b} rules", "remove": "Remove", "open": "Open all subjects", "shut": "Close all subjects", "unfold": "Unfold the whole sheet", "refold": "Fold the sheet"}},
    "ar": {"title": "كل القواعد التي تقف خلف اللوحة", "about": "كل قواعد التصميم في UIX-Map، وعددها %d في %d موضوعا، ومع كل قاعدة سببها: ابحث فيها، أو فلترها حسب الموضوع والقوة ونوع المنتج.",
           "lead": "%d قاعدة في %d موضوعا، بكلماتنا نحن، ومع كل قاعدة سببها. ولا يستخدم المشروع منها إلا ما يناسبه. اضغط موضوعا على الورقة، أو ابحث.",
           "subjects": "المواضيع", "unfold": "افتح الورقة كلها", "refold": "اطو الورقة", "search": "ابحث في القواعد", "wipe": "أفرغ البحث", "filters": "الفلاتر", "strength": "القوة", "all": "الكل",
           "core": "أساسية", "guard": "السلامة", "recommended": "موصى بها", "optional": "اختيارية", "part": "الجزء من الواجهة", "every": "كل الأجزاء", "fits": "مناسبة لـ", "any": "أي منتج",
           "way": "طريقة الاختيار في هذا السطر", "one": "اختيار واحد", "many": "أكثر من اختيار", "clear": "أزل الكل", "remove": "أزل", "none": "لا توجد قاعدة فيها كل هذا", "none2": "أزل واحدا من الفلاتر، أو جرب كلمة أقصر.",
           "open": "افتح كل المواضيع", "shut": "أغلق كل المواضيع", "eg": "مثال:", "only": "تُستخدم فقط مع:",
           "js": {"one": "قاعدة واحدة", "two": "قاعدتان", "few": "{n} قواعد", "many": "{n} قاعدة", "of": "{a} من {b} قاعدة", "remove": "أزل", "open": "افتح كل المواضيع", "shut": "أغلق كل المواضيع", "unfold": "افتح الورقة كلها", "refold": "اطو الورقة"}}}


def rules(lang):
    """(title, about, body, scripts) of the page of all rules."""
    w, key, tags, groups = WORDS[lang], lambda name: name if lang == "en" else name + "_ar", facets(), subjects()
    total = sum(len(g["rules"]) for g in groups)
    name = lambda facet, tag: tags[facet]["names"][tag][lang]
    levels = lambda r: ([r["level"]] + (["guard"] if r.get("guard") else []))
    where = lambda r: sorted({"%s:%s" % (f, t) for side in ("when", "suits") for f, ts in r.get(side, {}).items() for t in ts} | {"job:" + t for t in r["about"].get("job", [])})
    used_parts = {t for g in groups for r in g["rules"] for t in r["about"].get("part", [])}
    used_fits = {x for g in groups for r in g["rules"] for x in where(r)}

    def rule(r):
        text, why = r["en" if lang == "en" else "ar"], r.get(key("why")) or ""
        eg = '<p class="eg">%s %s</p>' % (w["eg"], esc(r[key("example")])) if r.get(key("example")) else ""
        only = [name(f, t) for f, ts in r.get("when", {}).items() for t in ts]
        return '<li class="rule" id="%s" data-l="%s" data-p="%s" data-f="%s"><div class="id"><a href="#%s">%s</a>%s</div><div class="say"><p>%s</p>%s</div><div class="why"><p>%s</p>%s</div></li>' % (
            r["id"], " ".join(levels(r)), " ".join(r["about"].get("part", [])), " ".join(where(r)), r["id"], r["id"], "".join('<span class="lv" data-l="%s">%s</span>' % (x, w[x]) for x in levels(r)),
            esc(text), eg, esc(why), '<p class="only"><b>%s</b> %s</p>' % (w["only"], esc((", " if lang == "en" else "، ").join(only))) if only else "")

    way = lambda k: '<span class="way" role="group" data-way="%s" aria-label="%s"><button type="button" value="one" title="%s" aria-label="%s">%s</button><button type="button" value="many" title="%s" aria-label="%s">%s</button></span>' % (
        k, w["way"], w["one"], w["one"], icon("circle-dot"), w["many"], w["many"], icon("square-check"))
    atlas = "".join('<a class="place" href="#s-%s" data-s="%s" data-a="%s" data-b="%s"><b class="num">%d</b><span>%s</span></a>' % (g["id"], g["id"], g["a"], g["b"], len(g["rules"]), esc(g[lang])) for g in groups)
    parts = "".join('<option value="%s">%s</option>' % (t["key"], esc(t[lang])) for t in tags["part"]["tags"] if t["key"] in used_parts)
    fits = "".join('<optgroup label="%s">%s</optgroup>' % (esc(f[lang]), "".join('<option value="%s:%s">%s</option>' % (k, t["key"], esc(t[lang])) for t in f["tags"] if "%s:%s" % (k, t["key"]) in used_fits)) for k, f in tags.items() if k != "part")
    pick = lambda id, label, first, options: '<label class="grp pick"><span class="name">%s</span><select id="%s"><option value="">%s</option>%s</select>%s</label>' % (label, id, first, options, icon("chevron-down"))
    body = """<section class="in open"><h1>%(title)s</h1><p>%(lead)s</p></section>
<div class="in"><div class="head"><h2 id="subjects">%(subjects)s</h2>%(way)s</div><nav class="paper atlas" aria-labelledby="subjects" data-depth="22" data-folded>%(atlas)s</nav><button type="button" class="btn btn-line unfold" aria-expanded="false">%(unfold_i)s<span>%(unfold)s</span></button></div>
<div class="bar" hidden><div class="in"><label class="grp find">%(search_i)s<span class="sr">%(search)s</span><input id="q" type="search" placeholder="%(search)s" autocomplete="off" spellcheck="false" enterkeyhint="search"><kbd aria-hidden="true">/</kbd><button type="button" class="wipe" aria-label="%(wipe)s">%(x)s</button></label>
<button type="button" class="more" aria-expanded="false" aria-controls="sets" aria-label="%(filters)s">%(filter_i)s<span>%(filters)s</span><b hidden></b></button>
<div class="sets" id="sets"><div class="grp rowed" role="group" aria-label="%(strength)s"><span class="name" aria-hidden="true">%(strength)s</span>%(levels)s%(way_l)s</div>%(part)s%(fits)s</div></div></div>
<div class="in"><div class="seen" hidden><p id="n" role="status"></p><div id="chips" class="chips"></div><button type="button" class="plain" id="clear">%(clear)s</button><button type="button" class="plain all" id="fold">%(fold_i)s<span>%(shut)s</span></button></div>
<div class="none" hidden><h2>%(none)s</h2><p>%(none2)s</p><button type="button" class="btn again">%(clear)s</button></div>
%(list)s</div><template id="x">%(x)s</template><div id="words" hidden data-words="%(words)s"></div>""" % dict(
        {k: v for k, v in w.items() if k != "js"}, lead=w["lead"] % (total, len(groups)), way=way("s"), way_l=way("l"), atlas=atlas, unfold_i=icon("map"), search_i=icon("search"), filter_i=icon("sliders-horizontal"), fold_i=icon("fold-vertical"), x=icon("x"),
        levels="".join('<button type="button" class="set" data-l="%s">%s<span class="num">0</span></button>' % (l, w[l or "all"]) for l in ("", "core", "guard", "recommended", "optional")),
        part=pick("part", w["part"], w["every"], parts), fits=pick("fits", w["fits"], w["any"], fits), words=esc(json.dumps(w["js"], ensure_ascii=False)),
        list="".join('<details class="subject" id="s-%s" data-s="%s" open style="--a:%s;--b:%s"><summary><span class="cut" aria-hidden="true"></span><h2>%s</h2><span class="num">%d</span>%s</summary><ol class="rows">%s</ol></details>' % (
            g["id"], g["id"], g["a"], g["b"], esc(g[lang]), len(g["rules"]), icon("chevron-down"), "".join(map(rule, g["rules"]))) for g in groups))
    return w["title"], w["about"] % (total, len(groups)), body, ["paper.js", "rules.js"], ["rules.css"]


MONTHS = {"en": "January February March April May June July August September October November December".split(), "ar": ["كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران", "تموز", "آب", "أيلول", "تشرين الأول", "تشرين الثاني", "كانون الأول"]}


def versions():
    """The entries of changes.json. The newest one must be the version of the plugin. It gets its date on the day of the release."""
    found, now = read(APP / "changes.json"), read(ROOT / "plugins/uixmap/.claude-plugin/plugin.json")["version"]
    if found[0]["version"] != now:
        raise SystemExit("site/app/changes.json has no entry for version %s, or it is not the first one." % now)
    if not found[0]["date"] and os.environ.get("GITHUB_BASE_REF") == "main":
        raise SystemExit("site/app/changes.json: write the date of version %s before it goes to main." % now)
    return found


def changes(lang):
    at, w = LANGS.index(lang), (lambda en, ar: en if lang == "en" else ar)
    say = lambda both: esc(both[at])
    found = versions()
    when = lambda v: '<time datetime="%s">%d %s %d</time>' % (v["date"], date.fromisoformat(v["date"]).day, MONTHS[lang][date.fromisoformat(v["date"]).month - 1], date.fromisoformat(v["date"]).year) if v["date"] else "<span>%s</span>" % w("Soon", "قريبا")
    new = found[0]
    body = '<section class="in open"><h1>%s</h1><p>%s</p></section>' % (w("What is new", "ما الجديد"), w("Every version of UIX-Map, the newest first. Claude Marketplace updates the plugin by itself.", "كل نسخة من UIX-Map، والأحدث أولا. ويحدّث Claude Marketplace الإضافة وحده."))
    tops = [p for p in new["parts"] if p.get("name")][:4]
    body += '<div class="in"><nav class="paper tops" data-run="%s" data-depth="24" aria-label="%s">%s</nav></div>' % (" ".join(RUN[1:]), w("In version", "في النسخة") + " " + new["version"],
        "".join('<a href="#new-%d"><b class="num" aria-hidden="true">%d</b><span>%s</span></a>' % (n + 1, n + 1, say(p["name"])) for n, p in enumerate(tops)))
    for k, v in enumerate(found):
        inner = "".join('<section%s>%s<ul>%s</ul></section>' % (' id="new-%d"' % (n + 1) if not k else "", "<h3>%s</h3>" % say(p["name"]) if p.get("name") else "", "".join("<li>%s</li>" % say(x) for x in p["list"])) for n, p in enumerate(v["parts"]))
        body += '<article class="in version%s" id="v%s"><header><p class="num" dir="ltr">%s</p>%s</header><div><h2>%s</h2>%s</div></article>' % ("" if k else " now", v["version"], v["version"], when(v), say(v["title"]), '<div class="parts">%s</div>%s' % (inner, "" if k else '<a class="btn btn-line" href="%s/upgrade/">%s</a>' % ("/ar" if lang == "ar" else "", w("Boards of 0.1? See what happens to them", "عندك لوحات من 0.1؟ شاهد ما يحدث لها"))))
    return w("What is new", "ما الجديد"), w("What changed in each version of UIX-Map, from the first one to today.", "ما تغير في كل نسخة من UIX-Map، من الأولى إلى اليوم."), body, ["paper.js"], ["changes.css"]


PARTS = [("start", "The start", "البداية", "What was understood and decided", "ما فُهم وما تقرر", "index understanding choices flows backend"), ("identity", "The identity", "الهوية", "Logo, colours and type", "الشعار والألوان والخط", "logo design-system"),
         ("shared", "Shared parts", "الأجزاء المشتركة", "What repeats on every page", "ما يتكرر في كل صفحة", "components texts"), ("pages", "The pages", "الصفحات", "Each page on its own board", "لكل صفحة لوحة", "page-head page-list page-cards-dark page-phone page-steps page-table page-wall explanation settings menu large-view")]


def board(shot):
    """The address of the board that a picture shows."""
    return "" if shot["file"] == "index.html" else re.sub(r"\.html$", "", shot["file"])


def shots(names):
    """These pictures of the whole project, for the home page."""
    by = {s["name"]: s for s in read(ROOT / "tools/reference.json")["pictures"]}
    return [{"name": n, "to": board(by[n]), "en": by[n]["shows"], "ar": by[n]["ar"]} for n in names]


def reference(lang):
    """One whole project that the plugin built: its four parts on the sheet, and every picture leads to its board."""
    w, shots = (lambda en, ar: en if lang == "en" else ar), read(ROOT / "tools/reference.json")["pictures"]
    missing = {s["name"] for s in shots} - {n for p in PARTS for n in p[5].split()}
    if missing:
        raise SystemExit("site/tools/sheets.py: PARTS does not name the pictures " + ", ".join(sorted(missing)))
    by = {s["name"]: s for s in shots}
    body = '<section class="in open"><h1>%s</h1><p>%s</p><p>%s</p><div class="row"><a class="btn" href="/reference/boards/">%s%s</a></div></section>' % (
        w("One whole project, from the first question to the last board", "مشروع كامل، من أول سؤال إلى آخر لوحة"),
        w("RiverCare is an invented hospital system, and UIX-Map built all of it: for phone, tablet, laptop and a screen on a wall. The names and the numbers are invented.", "RiverCare نظام مستشفى مخترع، بنته UIX-Map كله: للهاتف والجهاز اللوحي والحاسوب وشاشة معلقة. الأسماء والأرقام مخترعة."),
        w("The same project ships inside the plugin. Claude lays each board of yours beside it before you see it. It is a measure of quality, not a template: your product gets its own look.", "المشروع نفسه موجود داخل الإضافة. يضع Claude كل لوحة من لوحاتك بجانبه قبل أن تراها. هو مقياس للجودة وليس قالبا: لمنتجك شكله الخاص."),
        icon("map"), w("Open all the boards", "افتح كل اللوحات"))
    body += '<div class="in"><nav class="paper tops" data-run="%s" data-depth="24" aria-label="%s">%s</nav></div>' % (" ".join(RUN[1:]), w("Parts of the project", "أجزاء المشروع"),
        "".join('<a href="#%s"><b class="num" aria-hidden="true">%d</b><span>%s</span><small>%s</small></a>' % (p[0], n + 1, w(p[1], p[2]), w(p[3], p[4])) for n, p in enumerate(PARTS)))
    for id, en, ar, t, ta, names in PARTS:
        body += '<section class="in shots" id="%s"><h2>%s</h2><p>%s</p><div>%s</div></section>' % (id, w(en, ar), w(t, ta), "".join(
            '<figure><a href="/reference/boards/%s"><img src="/reference/pictures/%s.webp" alt="" width="1200" height="833" loading="lazy"><span>%s</span>%s</a></figure>' % (
                esc(board(by[n])), esc(n), esc(by[n]["shows"] if lang == "en" else by[n]["ar"]), icon("arrow-right", "ico-turn")) for n in names.split() if n in by))
    return w("One whole project", "مشروع كامل"), w("An invented hospital that UIX-Map designed from the first question to the last board: open every board, or look at a picture of each kind.", "مستشفى مخترع صممته UIX-Map من أول سؤال إلى آخر لوحة: افتح كل لوحة، أو انظر إلى صورة من كل نوع."), body, ["paper.js"], ["changes.css"]


def upgrade(lang):
    """For who has boards of the version before: what the step to this one does with them. The facts stand in plugins/uixmap/migrations."""
    t, at = read(APP / "upgrade.json"), LANGS.index(lang)
    say, own = lambda both: esc(both[at]), "/ar" if lang == "ar" else ""
    items = lambda list: "".join("<li>%s</li>" % say(x) for x in list)
    body = '<section class="in open"><h1>%s</h1><p>%s</p><div class="row"><a class="btn btn-line" href="%s/changes/">%s</a></div></section>' % (say(t["title"]), say(t["lead"]), own, "What is new in 0.2" if lang == "en" else "ما الجديد في 0.2")
    body += '<div class="in"><ol class="paper tops" data-run="%s" data-depth="24">%s</ol></div>' % (" ".join(RUN[1:]), "".join('<li><b class="num" aria-hidden="true">%d</b><span>%s</span><small>%s</small></li>' % (n + 1, say(a), say(b)) for n, (a, b) in enumerate(t["steps"])))
    body += '<section class="in part"><h2>%s</h2><div class="three">%s</div></section>' % (say(t["work"]), "".join('<section><h3>%s%s</h3><ul>%s</ul></section>' % (icon(i), say(g["name"]), items(g["list"])) for i, g in zip(("lock", "refresh-cw", "circle-check"), t["groups"])))
    body += '<section class="in part"><h2>%s</h2><dl class="say">%s</dl></section>' % (say(t["choose"]), "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (say(a["say"]), say(a["then"])) for a in t["answers"]))
    body += '<section class="in part asked"><div><h2>%s</h2><p>%s</p></div><ul>%s</ul></section>' % (say(t["asked"]), say(t["later"]), items(t["questions"]))
    return t["title"][at], t["about"][at], body, ["paper.js"], ["changes.css"]


PAGES = {"rules": rules, "reference": reference, "changes": changes, "upgrade": upgrade}
