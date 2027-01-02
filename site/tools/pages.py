"""The pages of the public site that are plain HTML: privacy, terms and a list of the library.
The home page and the library are drawn by a script. These can be read without one, by a person, a search engine or a tool."""
import html, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

esc = lambda s: html.escape(s, quote=True)
CHANGED = "2027-01-02"      # the day the words of privacy or terms last changed



def style(more=()):
    """The colours of the home page, then the arrangement of these pages."""
    home, css = (ROOT / "site/app/home.css").read_text(encoding="utf-8"), lambda name: (ROOT / "site/app" / name).read_text(encoding="utf-8")
    light, dark = (re.search(r"\[data-style=home\]%s(\{.*?\})" % mode, home, re.S).group(1) for mode in ("", r"\[data-mode=dark\]"))
    return ":root%s:root:lang(ar){--w-head:800;--lh-head:1.28}:root[data-mode=dark]%s@media(prefers-color-scheme:dark){:root:not([data-mode])%s}" % (light, dark, dark) + ":root{color-scheme:light}:root[data-mode=dark]{color-scheme:dark}" + "".join(map(css, ["pages.css", "paper.css", *more]))


# What the visitor chose on the home page holds here too: the theme is set before the page is drawn, and a language that is pressed is kept.
EARLY = (ROOT / "site/app/turn.js").read_text(encoding="utf-8") + """(()=>{const keep=(k,v)=>{try{if(v===undefined)return JSON.parse(localStorage.getItem('uixmap.'+k));localStorage.setItem('uixmap.'+k,JSON.stringify(v))}catch{return null}},root=document.documentElement;
root.dataset.mode=keep('mode')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light');
addEventListener('click',e=>{const t=e.target.closest?.('.lang,.mode');if(!t){const b=document.querySelector('.nav-box[open]');if(b&&!b.contains(e.target))b.open=false;return}
if(t.matches('.lang'))keep('lang',t.lang);else TURN(t,()=>{root.dataset.mode=root.dataset.mode==='dark'?'light':'dark';keep('mode',root.dataset.mode)})});
addEventListener('keydown',e=>{const b=document.querySelector('.nav-box[open]');if(e.key==='Escape'&&b){b.open=false;b.firstElementChild.focus()}})})()"""
NAV = [("/rules/", "Rules", "القواعد"), ("/reference/", "A whole project", "مشروع كامل"), ("/#/library", "Library", "المكتبة"), ("/changes/", "What is new", "ما الجديد")]


def page(links, path, title, about, body, lang="en", both=False, scripts=(), styles=()):
    """One page. both: it stands at /ar/... in Arabic too. Without it both languages are on the page."""
    import sheets
    w, own, url = (lambda en, ar: en if lang == "en" else ar), (lambda p: "/ar" + p if lang == "ar" else p), links["site"] + ("/ar" if lang == "ar" else "") + path
    nav = "".join('<a href="%s"%s>%s</a>' % (p if "#" in p else own(p), ' aria-current="page"' if p == path else "", w(en, ar)) for p, en, ar in NAV) + '<a href="%s">GitHub</a>' % links["github"]
    foot = [("/", "uixmap.com"), (own("/rules/"), w("Rules", "القواعد")), (own("/reference/"), w("A whole project", "مشروع كامل")), (own("/changes/"), w("What is new", "ما الجديد")), ("/components/", w("Components", "العناصر")), ("/privacy/", w("Privacy", "الخصوصية")), ("/terms/", w("Terms", "الشروط")), ("/llms.txt", "llms.txt"), (links["github"], "GitHub")]
    other = "ar" if lang == "en" else "en"
    code = ["(()=>{%s})()" % "".join((ROOT / "site/app" / n).read_text(encoding="utf-8") for n in scripts) + ";PAPER.start()"] if scripts else []
    return """<!doctype html>
<html lang="%(lang)s" dir="%(dir)s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s | UIX-Map</title>
<meta name="description" content="%(about)s"><link rel="canonical" href="%(url)s">%(twins)s<meta property="og:type" content="website"><meta property="og:site_name" content="UIX-Map"><meta property="og:title" content="%(title)s | UIX-Map"><meta property="og:description" content="%(about)s"><meta property="og:url" content="%(url)s"><meta property="og:image" content="%(site)s/og.jpg"><meta property="og:image:width" content="1280"><meta property="og:image:height" content="640"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/icon.png"><link rel="stylesheet" href="/fonts/home.css"><script>%(early)s</script><style>%(style)s</style></head>
<body><header class="top"><div class="in"><a class="logo" href="/"><img src="/mark.webp" width="42" height="42" alt=""><span dir="ltr">UIX-Map</span></a><details class="nav-box"><summary class="tool" aria-label="%(menu)s">%(menu_i)s</summary><nav class="nav" aria-label="%(main)s">%(nav)s</nav></details>
<button type="button" class="tool mode" aria-label="%(theme)s">%(moon)s%(sun)s</button>%(switch)s</div></header>
<main>%(body)s</main><footer class="end"><div class="in"><span lang="en" dir="ltr">Powered by <a href="https://jamkhana.com">Jamkhana LLC</a></span>%(foot)s</div></footer>%(code)s</body></html>
""" % {"lang": lang, "dir": "rtl" if lang == "ar" else "ltr", "title": esc(title), "about": esc(about), "url": url, "site": links["site"], "style": style(styles), "body": re.sub(r"UIX-Map(?![^<]*>)", "UIX-\u2060Map", body), "early": EARLY, "nav": nav, "main": w("Main", "الرئيسية"), "menu": w("Menu", "القائمة"), "theme": w("Light or dark", "فاتح أو داكن"),
       "menu_i": sheets.icon("menu"), "moon": sheets.icon("moon"), "sun": sheets.icon("sun"), "code": "".join("<script>%s</script>" % c.replace("</script", "<\\/script") for c in code),
       "twins": "".join('<link rel="alternate" hreflang="%s" href="%s%s%s">' % (h, links["site"], "/ar" if h == "ar" else "", path) for h in ("en", "ar", "x-default")) if both else "",
       "switch": '<a class="tool lang" lang="%s" hreflang="%s" href="%s%s">%s</a>' % (other, other, "/ar" if other == "ar" else "", path, "العربية" if other == "ar" else "English") if both else "",
       "foot": "".join('<a href="%s">%s</a>' % (esc(u), esc(t)) for u, t in foot)}


def words(lang, title, parts):
    """One article in one language. A part is (heading, paragraphs); the paragraphs are HTML of our own."""
    return '<article lang="%s" dir="%s"><h1>%s</h1>%s</article>' % (lang, "rtl" if lang == "ar" else "ltr", esc(title),
        "".join("<h2>%s</h2>%s" % (esc(h), "".join("<p>%s</p>" % p for p in ps)) for h, ps in parts))


def privacy(links):
    issues, maker = '<a href="%s/issues">GitHub</a>' % links["github"], '<a href="https://jamkhana.com"><bdi>Jamkhana LLC</bdi></a>'
    en = words("en", "Privacy", [
        ("Who we are", ["%s makes UIX-Map and runs uixmap.com. This page is about the plugin and this website. Last changed: %s." % (maker, CHANGED)]),
        ("The plugin", ["Its scripts and hooks collect nothing and send us nothing. It keeps its files in the design folder of your project and in one small settings file.",
                        "So that a plain yes is enough to approve a board, a hook keeps the messages you write in such a project in one file on your own computer, outside the project. It holds the last 200 entries at most, is never sent, and you can delete it with one command.",
                        "No script and no hook uses the network. When you choose parts of the component library, Claude opens them on uixmap.com and reads them there. The request holds only the address.",
                        "If you say yes, Claude puts the boards on one private claude.ai page, to open them on your phone. Only you see it until you share it.",
                        "Claude itself may open official pages, to check a library, a font or an icon set. What Claude reads goes to your model provider, as in any session, under the policy of that provider."]),
        ("This website", ["It has no accounts, no advertising and no analytics, and it sets no cookies. Fonts and pictures come from uixmap.com, and the site tells your browser to load nothing from any other company.",
                          "Your language, theme, style and chosen parts are kept in your own browser, so that the site remembers them. They are never sent. Clear the data of the site to remove them.",
                          "Cloudflare hosts the site and handles technical data, such as IP addresses, to deliver and protect it, under its own privacy policy."]),
        ("Questions", ["Open an issue on %s. An issue is public, so leave out anything private." % issues])])
    ar = words("ar", "الخصوصية", [
        ("من نحن", ["تصنع شركة %s إضافة UIX-Map وتدير موقع uixmap.com. وهذه الصفحة عن الإضافة وعن هذا الموقع. آخر تغيير: <bdi>%s</bdi>." % (maker, CHANGED)]),
        ("الإضافة", ["برامجها لا تجمع شيئا ولا ترسل إلينا شيئا. وتحفظ ملفاتها في مجلد التصميم في مشروعك وفي ملف إعدادات صغير واحد.",
                     "ولتكفي كلمة موافقة بسيطة لاعتماد اللوحة، يحفظ برنامج منها رسائلك التي تكتبها في هذا المشروع في ملف واحد على جهازك، خارج المشروع. فيه آخر 200 سطر على الأكثر، ولا يُرسل أبدا، وتحذفه بأمر واحد.",
                     "ولا يستخدم أي برنامج منها الشبكة. وحين تختار عناصر من المكتبة يفتحها Claude في uixmap.com ويقرؤها هناك، ولا يحمل الطلب إلا العنوان.",
                     "وإن وافقت وضع Claude اللوحات على صفحة خاصة في claude.ai لتفتحها على هاتفك. ولا يراها غيرك حتى تشاركها أنت.",
                     "وقد يفتح Claude نفسه صفحات رسمية ليتحقق من مكتبة أو خط أو مجموعة أيقونات. وما يقرؤه يذهب إلى مزود النموذج كما في أي جلسة، وفق سياسة ذلك المزود."]),
        ("هذا الموقع", ["لا حسابات فيه ولا إعلانات ولا أدوات تحليل، ولا يضع ملفات تعريف الارتباط. الخطوط والصور تأتي من uixmap.com، ويطلب الموقع من متصفحك ألا يحمّل شيئا من أي شركة أخرى.",
                        "تُحفظ لغتك ومظهرك وشكلك والأجزاء التي اخترتها في متصفحك أنت ليتذكرها الموقع، ولا تُرسل أبدا. امسح بيانات الموقع لتزيلها.",
                        "تستضيف Cloudflare الموقع، وتعالج بيانات تقنية مثل عناوين IP لتوصله وتحميه، وفق سياسة الخصوصية الخاصة بها."]),
        ("أسئلة", ["افتح موضوعا على %s. وما يُكتب هناك يراه الجميع، فلا تكتب شيئا خاصا." % issues])])
    return page(links, "/privacy/", "Privacy", "What the UIX-Map plugin and uixmap.com do with data: nothing is collected, and its scripts do not use the network.", '<div class="text">%s</div>' % (en + ar))


def terms(links):
    licence, issues = '<a href="%s/blob/main/LICENSE">%s</a>', '<a href="%s/issues">GitHub</a>' % links["github"]
    en = words("en", "Terms of use", [
        ("License", ["UIX-Map and its library are free and open source under the %s. You may use, copy, change and share them, at work too, as long as you keep the notice of the license. If this page and the license differ, the license decides." % (licence % (links["github"], "MIT license")),
                     "The icons are from Lucide (ISC license) and the fonts from Google Fonts (SIL Open Font License). Last changed: %s." % CHANGED]),
        ("What stays with you", ["UIX-Map works inside Claude Code, on your own account and under the terms of Anthropic. What Claude costs is between you and Anthropic.",
                                 "The checks find many faults, not all. Look at every board before you build from it, and let a native reader read the texts."]),
        ("No warranty", ["The plugin, the library and this website come as they are, with no warranty of any kind. As far as the law allows, Jamkhana LLC is not liable for a loss that comes from using them."]),
        ("Names", ["Anthropic did not make or endorse UIX-Map. Claude and Claude Code are names of Anthropic."]),
        ("Questions", ["Open an issue on %s." % issues])])
    ar = words("ar", "شروط الاستخدام", [
        ("الرخصة", ["UIX-Map ومكتبتها مجانيتان ومفتوحتا المصدر وفق %s. لك أن تستخدمهما وتنسخهما وتغيرهما وتشاركهما، وفي العمل أيضا، ما دمت تبقي نص الرخصة. وإن اختلفت هذه الصفحة عن الرخصة فالرخصة هي الحكم." % (licence % (links["github"], "رخصة MIT")),
                    "الأيقونات من Lucide (رخصة ISC) والخطوط من Google Fonts (رخصة SIL Open Font License). آخر تغيير: <bdi>%s</bdi>." % CHANGED]),
        ("ما يبقى عليك", ["تعمل UIX-Map داخل Claude Code، بحسابك أنت ووفق شروط Anthropic. وكلفة Claude بينك وبين Anthropic.",
                          "يجد الفحص أخطاء كثيرة لا كلها. فانظر إلى كل لوحة قبل أن تبني عليها، ودع من هي لغته يقرأ النصوص."]),
        ("بلا ضمان", ["تُقدَّم الإضافة والمكتبة وهذا الموقع كما هي، بلا أي ضمان. ولا تتحمل Jamkhana LLC، بقدر ما يسمح به القانون، خسارة تنتج عن استخدامها."]),
        ("الأسماء", ["ليست UIX-Map من صنع Anthropic ولا بتأييد منها. وClaude وClaude Code اسمان لشركة Anthropic."]),
        ("أسئلة", ["افتح موضوعا على %s." % issues])])
    return page(links, "/terms/", "Terms of use", "The terms for the free UIX-Map plugin, its component library and uixmap.com: MIT license, no warranty.", '<div class="text">%s</div>' % (en + ar))


def components(links, groups, looks):
    parts = [g for g in groups if g.get("kind") != "model"]
    count, screens = sum(len(g["items"]) for g in parts), [i for g in groups if g.get("kind") == "model" for i in g["items"]]
    row = lambda i, kind: '<dt><a href="/#/%s/%s">%s</a><span lang="ar" dir="rtl">%s</span></dt><dd>%s</dd>' % (kind, esc(i["id"]), esc(i["en"]), esc(i["ar"]), esc(i.get("use", {}).get("en", "").strip()))
    body = "<h1>Every component</h1><p>%d components and %d finished screens, each one drawn in %d styles, in English and Arabic, light and dark. Open one to see it in all of them and to copy its HTML.</p>" % (count, len(screens), len(looks))
    body += '<nav aria-label="Groups"><ul>%s<li><a href="#screens">Finished screens</a></li></ul></nav>' % "".join('<li><a href="#%s">%s</a></li>' % (esc(g["id"]), esc(g["en"])) for g in parts)
    body += "<h2>Styles</h2><dl>%s</dl>" % "".join('<dt><a href="/#/style/%s">%s</a><span lang="ar" dir="rtl">%s</span></dt><dd>Fits: %s</dd>' % (esc(s["id"]), esc(s["en"]), esc(s["ar"]), esc(s["fits"]["en"])) for s in looks)
    for g in parts:
        body += '<h2 id="%s">%s</h2><dl>%s</dl>' % (esc(g["id"]), esc(g["en"]), "".join(row(i, "part") for i in g["items"]))
    body += '<h2 id="screens">Finished screens</h2><dl>%s</dl>' % "".join(row(i, "model") for i in screens)
    return page(links, "/components/", "Every component", "The %d components and %d finished screens of the UIX-Map library, what each one is for, and the %d styles they are drawn in." % (count, len(screens), len(looks)), '<div class="text">%s</div>' % body)


def boards(out):
    """The boards themselves, built now with the plugin of today, so that the site never shows an older one."""
    import tempfile
    sys.path.insert(0, str(ROOT / "tools"))
    import reference as project
    with tempfile.TemporaryDirectory() as folder:
        made = project.build(Path(folder) / "rivercare")
        for one in made.glob("*.html"):
            (out / "reference/boards").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(one, out / "reference/boards" / one.name)
    shutil.copytree(project.PICTURES, out / "reference/pictures")


def write(out, links, groups, looks):
    """Writes the pages and gives back their addresses, for the site map."""
    made = {"/privacy/": privacy(links), "/terms/": terms(links), "/components/": components(links, groups, looks)}
    import sheets
    for name, make in sheets.PAGES.items():
        for lang in sheets.LANGS:
            title, about, body, scripts, styles = make(lang)
            made["%s/%s/" % ("/ar" if lang == "ar" else "", name)] = page(links, "/%s/" % name, title, about, body, lang, True, scripts, styles)
    for path, text in made.items():
        (out / path.strip("/")).mkdir(parents=True)
        (out / path.strip("/") / "index.html").write_text(text, encoding="utf-8")
    shutil.copyfile(ROOT / "site/app/brand/mark.webp", out / "mark.webp")
    boards(out)
    return list(made)


def structured(links, about, faq):
    """What the home page says to a search engine, as schema.org data."""
    maker = {"@type": "Organization", "name": "Jamkhana LLC", "url": "https://jamkhana.com"}
    return [
        {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "UIX-Map", "alternateName": "UIX-Map: UI/UX Design Boards", "url": links["site"] + "/",
         "description": "A free plugin for Claude Code. It studies your product, asks what it does not know, then designs every page as a board that lives in your project.",
         "applicationCategory": "DeveloperApplication", "applicationSubCategory": "Claude Code plugin", "operatingSystem": "macOS", "softwareVersion": about["version"],
         "license": "https://opensource.org/licenses/MIT", "downloadUrl": links["market"], "codeRepository": links["github"], "image": links["site"] + "/og.jpg",
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "author": maker, "publisher": maker, "sameAs": [links["github"], links["market"]]},
        {"@context": "https://schema.org", "@type": "WebSite", "name": "UIX-Map", "url": links["site"] + "/", "inLanguage": ["en", "ar"]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["en"][0], "acceptedAnswer": {"@type": "Answer", "text": f["en"][1]}} for f in faq]}]
