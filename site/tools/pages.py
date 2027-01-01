"""The pages of the public site that are plain HTML: privacy, terms and a list of the library.
The home page and the library are drawn by a script. These can be read without one, by a person, a search engine or a tool."""
import html, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

esc = lambda s: html.escape(s, quote=True)
CHANGED = "2026-12-29"      # the day the words of privacy or terms last changed

STYLE = """:root{color-scheme:light dark;--page:light-dark(#fbfaff,#03030e);--ink:light-dark(#0f0735,#fff);--ink-2:light-dark(#4a4270,#c6c0e8);--line:light-dark(#ddd8f3,#2a2258);--link:light-dark(#4318cf,#c7b7ff)}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:18px/1.65 "Zain",system-ui,sans-serif}
header,main,footer{inline-size:min(100% - 40px,860px);margin-inline:auto}header{display:flex;align-items:center;gap:12px;padding-block:18px}header img{display:block;border-radius:11px}header a{display:flex;align-items:center;gap:10px;font:600 22px/1.2 "Fredoka","Zain",sans-serif;color:inherit;text-decoration:none}
main{padding-block:24px 56px}h1,h2,h3{font-family:"Fredoka","Zain",sans-serif;font-weight:600;line-height:1.25}h1{font-size:clamp(32px,6vw,48px);margin:0 0 12px}h2{font-size:26px;margin:44px 0 8px}h3{font-size:20px;margin:28px 0 4px}:lang(ar) h1,:lang(ar) h2,:lang(ar) h3{font-weight:800}
p,li,dd{color:var(--ink-2)}a{color:var(--link);text-underline-offset:.25em}a:focus-visible{outline:3px solid var(--link);outline-offset:3px;border-radius:4px}article+article{margin-block-start:64px;padding-block-start:40px;border-block-start:2px solid var(--line)}
dl{margin:0}dt{margin-block-start:14px;font-weight:700}dt a{margin-inline-end:10px}dt span{font-weight:400;color:var(--ink-2)}dd{margin:0}nav ul{display:flex;flex-wrap:wrap;gap:4px 18px;padding:0;list-style:none}nav a{display:inline-block;padding-block:6px}
footer{display:flex;flex-wrap:wrap;gap:6px 22px;padding-block:22px 40px;border-block-start:2px solid var(--line);font-size:16px}"""


def page(links, path, title, about, body):
    foot = [("/", "uixmap.com"), ("/components/", "Components"), ("/reference/", "A whole project"), ("/privacy/", "Privacy"), ("/terms/", "Terms"), ("/llms.txt", "llms.txt"), (links["github"], "GitHub")]
    return """<!doctype html>
<html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s | UIX-Map</title>
<meta name="description" content="%(about)s"><link rel="canonical" href="%(url)s"><meta property="og:type" content="website"><meta property="og:site_name" content="UIX-Map"><meta property="og:title" content="%(title)s | UIX-Map"><meta property="og:description" content="%(about)s"><meta property="og:url" content="%(url)s"><meta property="og:image" content="%(site)s/og.jpg"><meta property="og:image:width" content="1280"><meta property="og:image:height" content="640"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/icon.png"><link rel="stylesheet" href="/fonts/home.css"><style>%(style)s</style></head>
<body><header><a href="/"><img src="/icon.png" width="44" height="44" alt=""><span>UIX-Map</span></a></header>
<main>%(body)s</main><footer><span lang="en" dir="ltr">Powered by <a href="https://jamkhana.com">Jamkhana LLC</a></span>%(foot)s</footer></body></html>
""" % {"title": esc(title), "about": esc(about), "url": links["site"] + path, "site": links["site"], "style": STYLE, "body": body,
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
                        "One script can use the network, and only after your yes: it downloads the components you named from uixmap.com. The request holds only the name of the file.",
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
                     "يستطيع برنامج واحد استخدام الشبكة، بعد موافقتك فقط: ينزّل العناصر التي سميتها من uixmap.com. ولا يحمل الطلب إلا اسم الملف.",
                     "وإن وافقت وضع Claude اللوحات على صفحة خاصة في claude.ai لتفتحها على هاتفك. ولا يراها غيرك حتى تشاركها أنت.",
                     "وقد يفتح Claude نفسه صفحات رسمية ليتحقق من مكتبة أو خط أو مجموعة أيقونات. وما يقرؤه يذهب إلى مزود النموذج كما في أي جلسة، وفق سياسة ذلك المزود."]),
        ("هذا الموقع", ["لا حسابات فيه ولا إعلانات ولا أدوات تحليل، ولا يضع ملفات تعريف الارتباط. الخطوط والصور تأتي من uixmap.com، ويطلب الموقع من متصفحك ألا يحمّل شيئا من أي شركة أخرى.",
                        "تُحفظ لغتك ومظهرك وشكلك والأجزاء التي اخترتها في متصفحك أنت ليتذكرها الموقع، ولا تُرسل أبدا. امسح بيانات الموقع لتزيلها.",
                        "تستضيف Cloudflare الموقع، وتعالج بيانات تقنية مثل عناوين IP لتوصله وتحميه، وفق سياسة الخصوصية الخاصة بها."]),
        ("أسئلة", ["افتح موضوعا على %s. وما يُكتب هناك يراه الجميع، فلا تكتب شيئا خاصا." % issues])])
    return page(links, "/privacy/", "Privacy", "What the UIX-Map plugin and uixmap.com do with data: nothing is collected, and one script can use the network only after your yes.", en + ar)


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
    return page(links, "/terms/", "Terms of use", "The terms for the free UIX-Map plugin, its component library and uixmap.com: MIT license, no warranty.", en + ar)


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
    return page(links, "/components/", "Every component", "The %d components and %d finished screens of the UIX-Map library, what each one is for, and the %d styles they are drawn in." % (count, len(screens), len(looks)), body)


def reference(links):
    """One whole project that the plugin built: what it is, the boards to open, and a picture of each kind."""
    shots = json.loads((ROOT / "tools/reference.json").read_text(encoding="utf-8"))["pictures"]
    body = """<style>.ref{display:grid;gap:28px 24px;grid-template-columns:repeat(auto-fill,minmax(min(100%%,390px),1fr));margin-block-start:36px}.ref figure{margin:0}.ref a{display:block;border:1px solid var(--line);border-radius:12px;overflow:hidden}.ref img{display:block;inline-size:100%%;block-size:auto;aspect-ratio:36/25;object-fit:cover;object-position:top}.ref figcaption{margin-block-start:8px;color:var(--ink-2);line-height:1.5}.ref figcaption span{display:block}.ref-go{display:inline-block;padding:12px 20px;border-radius:12px;background:var(--ink);color:var(--page);font-weight:700;text-decoration:none}.ref-go:hover{text-decoration:underline}article+article{margin-block-start:36px;padding-block-start:28px}</style>
<article lang="en"><h1>One whole project, from the first question to the last board</h1><p>RiverCare is an invented hospital system. UIX-Map built all of it: what it understood, the logo, the design system, the shared parts, the texts in two languages, the journeys, what the server must give, and the pages for phone, tablet, laptop and a screen on a wall. The names and the numbers are invented.</p><p>The same project ships inside the plugin. Claude lays each board of yours beside it before you see it, and we compare every picture here before each release. It is a measure of quality, not a template: your product gets its own look.</p><p><a class="ref-go" href="/reference/boards/">Open the boards</a></p></article>
<article lang="ar" dir="rtl"><h1>مشروع كامل، من أول سؤال إلى آخر لوحة</h1><p>RiverCare نظام مستشفى مخترع، بنته UIX-Map كله: ما فهمته، والشعار، ونظام التصميم، والأجزاء المشتركة، والنصوص بلغتين، والرحلات، وما يجب أن يعطيه الخادم، والصفحات على الهاتف والجهاز اللوحي والحاسوب وشاشة معلقة. الأسماء والأرقام مخترعة.</p><p>المشروع نفسه موجود داخل الإضافة. يضع Claude كل لوحة من لوحاتك بجانبه قبل أن تراها، ونقارن كل صورة هنا قبل كل إصدار. هو مقياس للجودة وليس قالبا: لمنتجك شكله الخاص.</p><p><a class="ref-go" href="/reference/boards/">افتح اللوحات</a></p></article>
<div class="ref">%s</div>""" % "".join('<figure><a href="/reference/pictures/%s.webp"><img src="/reference/pictures/%s.webp" alt="%s" width="1200" height="833" loading="lazy"></a><figcaption><span>%s</span><span lang="ar" dir="rtl">%s</span></figcaption></figure>' % (esc(s["name"]), esc(s["name"]), esc(s["shows"]), esc(s["shows"]), esc(s["ar"])) for s in shots)
    return page(links, "/reference/", "One whole project", "An invented hospital that UIX-Map designed from the first question to the last board: open every board, or look at a picture of each kind.", body)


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
    made = {"/privacy/": privacy(links), "/terms/": terms(links), "/components/": components(links, groups, looks), "/reference/": reference(links)}
    for path, text in made.items():
        (out / path.strip("/")).mkdir()
        (out / path.strip("/") / "index.html").write_text(text, encoding="utf-8")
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
