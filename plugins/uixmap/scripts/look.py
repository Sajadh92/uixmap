"""The look of a product: the drawn directions, the owner's choice, and signs of a dated look.

<design>/look/look.json        what each direction is, where it comes from, and the choice
<design>/look/directions.html  one page that draws them; `build` copies it to dist/look.html
<design>/look/art.json         the ideas of the chosen look that must be carried through: references/art.md

A finding here is a hint for a person. No script can say that something is beautiful.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import html.parser
import json
import os
import re

import colour
import consent
import uixlib
from uixlib import Finding

JSON, PAGE, OUT, DRAFT = "look/look.json", "look/directions.html", "dist/look.html", "look/draft.html"
ART, ART_MOST = uixlib.ART, 4       # the ideas of the look; more than four and nobody remembers one
ART_KEYS = {"idea": "what it is, in one sentence", "carries": "what it tells people", "small": "what it becomes on a small screen or a small part",
            "dark": "what it becomes in the other theme", "direction": "what turns in the other direction of text",
            "still": "what is left when nothing may move", "limit": "how much of it is enough"}
AXES = ("type", "colour", "shape", "depth", "layout", "picture", "controls", "motion")
PARTS = ("screen", "button", "field", "error", "search", "select", "checkbox", "radio", "switch", "number",
         "slider", "date", "file", "tabs", "steps", "status", "message")
LAWS = (2, 4)                       # what an edge, a shadow and a chosen thing mean: few enough to remember
LEAST, SAME = 3, 4                  # directions to draw; axes that two of them may share
FONT_HOSTS = ("https://fonts.googleapis.com/", "https://fonts.gstatic.com/")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SYSTEM = ("system-ui", "-apple-system", "blinkmacsystemfont", "sans-serif", "serif", "arial", "tahoma", "segoe ui", "roboto",
          "helvetica", "helvetica neue", "times new roman", "ui-sans-serif")
SIGNS = 3                           # so many signs together make a warning
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


class UsageError(Exception):
    """A wrong argument or a wrong file: exit 2."""


class Refused(Exception):
    """The choice cannot be saved: exit 3."""


def filled(value):
    return isinstance(value, str) and value.strip() != ""


def table(value):
    return value if isinstance(value, dict) else {}


def rows(value):
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def text(project, rel):
    try:
        with open(project.path(*rel.split("/")), "rb") as fh:
            return fh.read().decode("utf-8-sig")
    except (OSError, ValueError):
        return ""


def data_of(project, rel=JSON):
    try:
        return table(uixlib.read_json(project.path(*rel.split("/"))))
    except FileNotFoundError:
        return {}


def directions(data):
    return [d for d in rows(data.get("directions")) if filled(d.get("id"))]


def names_of(data, direction):
    return [direction["id"]] + [n for n in table(direction.get("name")).values() if filled(n)]


def worded(value):
    """A text in one language or in several is there."""
    return filled(value) or any(map(filled, table(value).values()))


def laws_of(direction):
    given = direction.get("laws")
    return [law for law in given if worded(law)] if isinstance(given, list) else []


def styles():
    """{id: row} of the styles of the library, from the list that the plugin ships."""
    try:
        listed = uixlib.read_json(os.path.join(uixlib.data_dir(), "library.json"))
    except (OSError, uixlib.BadJson):
        return {}
    return {row["id"]: row for row in rows(table(listed).get("styles")) if filled(row.get("id"))}


def undrawn(data):
    """The mix that the owner asked for, while no direction draws it."""
    asked = table(data.get("asked"))
    need = {asked.get("direction")} | {v for v in table(asked.get("mix")).values() if isinstance(v, str)}
    if not asked.get("direction") or any(isinstance(d.get("mix_of"), list) and need <= set(map(str, d["mix_of"])) for d in directions(data)):
        return None
    return asked


def chosen(project):
    """The direction the owner chose, or None when there is none or it changed since."""
    return uixlib.look_chosen(data_of(project), text(project, PAGE))


def network(value):
    """(place, address) of everything in this code or attribute that is on another server. Names of XML formats are no address."""
    for match in re.finditer(r"""https?://[^\s"'<>)\\]+|(?:(?<=["'(=,\s])|^)//[\w-]+(?:\.[\w-]+)+[^\s"'<>)\\]*""", value, re.I):
        link = match.group(0).lower()
        if not (link + "/").startswith(FONT_HOSTS) and not link.startswith("http://www.w3.org/"):
            yield match.start(), match.group(0)


class Page(html.parser.HTMLParser):
    """Which parts are drawn inside each data-look, and what the page loads."""

    WORDS = ("alt", "title", "placeholder", "value", "content", "label")       # text to read, not an address to load

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.drawn, self.loads = [], {}, []

    def handle_starttag(self, tag, attrs):
        given = {k: v or "" for k, v in attrs}
        look = given.get("data-look") or (self.open[-1][1] if self.open else None)
        if look:
            self.drawn.setdefault(look, set()).update(given.get("data-part", "").split())
        for key, value in given.items():
            if key not in self.WORDS and not key.startswith(("aria-", "data-")) and not (tag == "a" and key == "href"):
                self.loads += [(self.getpos()[0], link) for _, link in network(value.strip())]
        if tag not in VOID:
            self.open.append((tag, look))

    def handle_data(self, data):
        if self.open and self.open[-1][0] in ("script", "style"):
            self.loads += [(self.getpos()[0] + data.count("\n", 0, at), link) for at, link in network(data)]

    def handle_endtag(self, tag):
        for n in range(len(self.open) - 1, -1, -1):
            if self.open[n][0] == tag:
                del self.open[n:]
                return


def check(project):
    """Findings L01 to L10."""
    data, found, known = data_of(project), [], styles()

    def add(code, message, level="error", rel=JSON, line=0):
        found.append(Finding(code, level, rel, line, message, ""))

    if not data:
        add("L01", "There is no look yet. See references/look.md.")
        return found
    if not filled(data.get("screen")):
        add("L01", "\"screen\" is empty. Name the real screen of this product that every direction draws.")
    all_of, ids = directions(data), set()
    for n, one in enumerate(rows(data.get("directions")), 1):
        name = one.get("id") if filled(one.get("id")) else "number %d" % n
        if not filled(one.get("id")) or name in ids:
            add("L01", "Direction %s has no \"id\" of its own." % name)
        ids.add(name)
        for key in ("idea", "remember", "risk"):
            if not worded(one.get(key)):
                add("L01", "Direction \"%s\" has no \"%s\"." % (name, key))
        for axis in AXES:
            if not filled(table(one.get("axes")).get(axis)):
                add("L01", "Direction \"%s\" does not say its %s." % (name, axis))
        facts = one.get("from")
        if not isinstance(facts, list) or not any(map(filled, facts)):
            add("L04", "Direction \"%s\" names no fact of this product under \"from\". A look that fits any product "
                       "is thrown away." % name)
        if not LAWS[0] <= len(laws_of(one)) <= LAWS[1]:
            add("L08", "Direction \"%s\" has %d laws. Write %d to %d under \"laws\": what an edge means, what a shadow means, how a "
                       "chosen thing looks." % (name, len(laws_of(one)), *LAWS))
        near = table(one.get("near"))
        if near.get("style") != "none" and known and near.get("style") not in known or not worded(near.get("different")):
            add("L09", "Direction \"%s\" does not say which style of the library is closest. Write \"near\": {\"style\": an id of "
                       "`library.py list` or \"none\", \"different\": what is not the same}." % name)
        for source in one.get("mix_of") if isinstance(one.get("mix_of"), list) else []:
            if source not in {d["id"] for d in all_of} or source == name:
                add("L10", "Direction \"%s\" is a mix of \"%s\", which is not there." % (name, source))
    own = [d for d in all_of if not d.get("mix_of")]
    if data.get("kept") and not os.path.isfile(project.path("migration", str(data["kept"]), "source.json")):
        add("L02", "\"kept\" names the source \"%s\", which is not there: migrate.py list." % data["kept"])
    if len(own) < LEAST and not (data.get("kept") and own):          # a finished design keeps its look, so there is nothing to choose between
        add("L02", "%d directions. Draw at least %d, so that the owner compares and does not only nod." % (len(own), LEAST))
    for n, one in enumerate(all_of):
        for other in all_of[n + 1:]:
            same = [a for a in AXES if filled(table(one.get("axes")).get(a))
                    and table(one["axes"])[a].strip().lower() == str(table(other.get("axes")).get(a) or "").strip().lower()]
            related = {one["id"], other["id"]} & set(map(str, (one.get("mix_of") or []) + (other.get("mix_of") or [])))
            if len(same) >= SAME and not related:
                add("L03", "\"%s\" and \"%s\" are the same in %s. That is one direction in two colours."
                    % (one["id"], other["id"], ", ".join(same)))
    source = text(project, PAGE)
    if not source.strip():
        add("L05", "The page with the drawn directions is missing.", rel=PAGE)
    else:
        page, left = Page(), table(data.get("leave_out"))
        page.feed(source)
        for one in all_of:
            missing = [p for p in PARTS if p not in page.drawn.get(one["id"], set()) and not filled(left.get(p))]
            if missing:
                add("L05", "Direction \"%s\" does not draw: %s. Draw it with data-part inside data-look=\"%s\", or give a "
                           "reason in \"leave_out\"." % (one["id"], ", ".join(missing), one["id"]), rel=PAGE)
        for line, link in page.loads:
            add("L06", "The page loads \"%s\". Only Google Fonts may come from the network here." % link[:80], rel=PAGE, line=line)
    if undrawn(data):
        add("L07", "The owner asked for a mix that nobody has drawn yet: \"%s\" with %s. Draw it as one direction more (\"mix_of\"), and show it."
            % (undrawn(data)["direction"], ", ".join("%s from \"%s\"" % m for m in table(undrawn(data).get("mix")).items())), "warning")
    elif not chosen(project):
        add("L07", "The chosen direction changed after the choice. Show it again." if table(data.get("choice")).get("direction")
            else "The owner has not chosen a direction yet.", "warning")
    return found


# ---------------------------------------------------------------- the ideas of the look

def art(project):
    """(ideas, findings L11 and L12). No idea is a good answer: a quiet product says so in "quiet"."""
    data, found, seen = data_of(project, ART), [], set()

    def add(code, message, level="error"):
        found.append(Finding(code, level, ART, 0, message, ""))

    ideas = rows(data.get("ideas"))
    if not data:
        add("L11", "Nobody wrote which ideas this look carries. See references/art.md; a quiet look says why in \"quiet\".", "warning")
    elif not ideas and not worded(data.get("quiet")):
        add("L11", "No \"ideas\", and \"quiet\" does not say why this look needs none.")
    if len(ideas) > ART_MOST:
        add("L11", "%d ideas. Keep %d at most: an idea that is everywhere is a habit, and five are noise." % (len(ideas), ART_MOST))
    for number, one in enumerate(ideas, 1):
        name = one["id"] if filled(one.get("id")) else "number %d" % number
        if not filled(one.get("id")) or name in seen:
            add("L12", "Idea %s has no \"id\" of its own." % name)
        seen.add(name)
        for key, what in ART_KEYS.items():
            if not worded(one.get(key)):
                add("L12", "Idea \"%s\" does not say \"%s\": %s." % (name, key, what))
        for key in ("where", "never"):
            if not isinstance(one.get(key), list) or not any(map(worded, one[key])):
                add("L12", "Idea \"%s\" has no list \"%s\"." % (name, key))
    return ideas, found


def art_of_style(style):
    """The ideas that the plugin knows in a style of the library."""
    listed = table(uixlib.read_json(os.path.join(uixlib.data_dir(), "art.json")).get("styles"))
    if style not in listed:
        raise UsageError("There is no style \"%s\": library.py list." % style)
    return listed[style]


def told(ideas):
    """One block of lines for each idea, as the designer and the art reviewer read it."""
    word = lambda value: value if isinstance(value, str) else " / ".join(str(v) for v in table(value).values())
    out = []
    for one in ideas:
        out.append("%s: %s" % (one.get("id"), word(one.get("idea"))))
        out += ["  %s: %s" % (key, word(one.get(key)) if key in ART_KEYS else "; ".join(map(word, one.get(key) or [])))
                for key in ("carries", "where", "never", "small", "dark", "direction", "still", "limit")]
    return out


# ---------------------------------------------------------------- signs of a dated look

def leaves(value, path=()):
    if isinstance(value, dict):
        if "$value" in value:
            yield path, value["$value"]
        else:
            for key, inner in value.items():
                yield from leaves(inner, path + (key,))


def ratio(project, theme):
    """Contrast between the page and a card in one theme, or None."""
    ramps = {".".join(p): v for p, v in leaves(data_of(project, "tokens/primitives.json"))}

    def solid(name):
        value = table(table(table(theme).get("bg")).get(name)).get("$value")
        for _ in range(6):
            link = re.fullmatch(r"\{([\w.-]+)\}", str(value or ""))
            if not link:
                break
            value = ramps.get(link.group(1), ramps.get(re.sub(r"^color\.", "", link.group(1))))
        try:
            return uixlib.rgba_from_hex(value)
        except (TypeError, ValueError, AttributeError):
            return None

    first, second = solid("page"), solid("surface")
    return colour.contrast(first, second) if first and second else None


def signs(project):
    """Plain sentences, one for each measured sign. One sign alone is often a good choice."""
    out, space, kind = [], data_of(project, "tokens/space.json"), data_of(project, "tokens/type.json")
    corners = {v for p, v in leaves(table(space.get("radius"))) if p[-1:] != ("full",)}
    if len(corners) == 1:
        out.append("Every corner has the same radius.")
    families = [v for p, v in leaves(table(kind.get("family"))) if p != ("mono",)]
    firsts = [str((v if isinstance(v, list) else str(v).split(","))[0]).strip(" \"'").lower() for v in families if v]
    if firsts and all(f in SYSTEM for f in firsts):
        out.append("Every language uses the font of the device, so the type has no voice of its own.")
    sizes = [v for _, v in leaves(table(kind.get("size"))) if isinstance(v, (int, float))]
    if sizes and max(sizes) < 1.8 * sorted(sizes)[len(sizes) // 2]:
        out.append("The largest text is less than 1.8 times the middle size: nothing leads the eye.")
    values = [ratio(project, t) for t in table(data_of(project, "tokens/semantic.json").get("themes")).values()]
    if any(v and v < 1.06 for v in values):
        out.append("In one theme or more a card has almost the same colour as the page behind it, so only a line or a shadow tells them apart.")
    styles = []
    top = project.path("components")
    for name in sorted(os.listdir(top)) if os.path.isdir(top) else []:
        style = uixlib.strip_css_comments(text(project, "components/%s/component.css" % name))
        if style.strip():
            styles.append(style)
    if len(styles) >= 3:
        lined = sum(bool(re.search(r"border(?:-[\w-]+)?\s*:[^;}]*var\(--border-(?:main|subtle|thin)", s)) for s in styles)
        if lined > .6 * len(styles):
            out.append("%d of %d components are held together by a line around them." % (lined, len(styles)))
        moving = sum(bool(re.search(r"(?:transition|animation)(?:-[\w-]+)?\s*:", s)) for s in styles)
        if moving < .3 * len(styles):
            out.append("Only %d of %d components answer a press or a change with movement." % (moving, len(styles)))
    return out


# ---------------------------------------------------------------- the choice

# "The second one", "الثاني". A bare "second" is also a piece of time.
ORDINALS = (("first", "[اأ]ول[ىي]?", "یەکەم"), ("second", "ثاني[ةه]?", "دووەم"), ("third", "ثالث[ةه]?", "سێیەم"),
            ("fourth", "رابع[ةه]?", "چوارەم"), ("fifth", "خامس[ةه]?", "پێنجەم"))
COUNT_WORDS = ("one|واحد", "two|[اإ]?ثنين", "three|ثلاث[ةه]", "four|[أا]ربع[ةه]", "five|خمس[ةه]")
NOUN = r"(?:one|direction|option|look|design|style)"
# A number before one of these counts something else: "give me 1 more day".
COUNTED = r"(?!\s*(?:more|other|times?|days?|weeks?|months?|hours?|minutes?|things?|changes?|notes?|يوم|[أا]يام|[أا]سبوع|ساع\w*|دقيق\w*|" \
          r"دقايق|شهر|مر[ةه]|مرات|شغل\w*|ملاحظ\w*|تعديل\w*)(?!\w))"
EXCEPT = re.compile(r"(?<!\w)(?:but|except|excluding|besides|without|other than|rather than|instead of|less than|غير|عدا|ما ?عدا|[إا]لا|سوى|"
                    r"بدل|بدون|بلا|جگە لە|بێجگە لە)(?!\w)", re.I)


# The only words that may stand beside the name in a sentence that takes it. One other word ("drop", "why", "boring") and it is no
# choice: a list of the ways to say no is never whole, and asking again costs the owner one short sentence.
TAKES = re.compile(
    r"(?:\W|(?<!\w)(?:i|i'll|i'd|i'm|we|we'll|my|our|me|it|it's|is|the|a|let's|let us|please|thanks|then|now|yes|yep|yeah|ok|okay|sure|great|perfect|"
    r"will|would|definitely|just|only|both|all|most|more|best|favou?rite|choice|answer|number|no\.|option|direction|look|design|style|"
    r"take|taking|choose|chose|choosing|pick|picked|picking|select|want|like|liked|love|loved|prefer|go|going|went|with|for|on|use|using|start|from|"
    r"approve|approved|accept|to|be|"
    r"[أا]ني|[أا]نا|[إا]حنا|نحن|رقم|ال?[أا]تجاه|ال?شكل|ال?خيار|ال?تصميم|ال?ستايل|هو|هي|هذا|هاي|هذه|نعم|[إا]ي|تمام|ماشي|زين|[أا]وكي?|خلص|خلاص|"
    r"[أا]ختار\w*|[أا]ختر\w*|نختار|اختياري|[أا]ريد|نريد|[أا]خذ|[أا]خذت|ناخذ|نأخذ|خذ|[أا]عتمد\w*|نعتمد|موافق\w*|[أا]وافق|على|[أا]فضل|نفضل|[أا]حب|حبيت|"
    r"beautiful|lovely|nice|amazing|excellent|final|looks|one|that|this|than|of|them|at|much|very|and|حلو[ةه]?|جميل[ةه]?|رائع[ةه]?|ممتاز[ةه]?|[أا]فضل|ال[أا]فضل|ال[أا]حلى|الكل|كل|جميعا|نهائي|[أا]عتمد(?:ها|ه|وه|وها)|[أا]ختار(?:ها|ه)|فقط|لو سمحت|رجاء|عجبني|عجبتني|عجبنا|عجبتنا|يعجبني|تعجبني|[أا]حلى|خلي|خلينا|خلنا|نمشي|[أا]مشي|نروح|كلش|جدا|هم|هسه|"
    r"من|ئەمە|ژمارە|دیزاینی|هەڵدەبژێرم|هەڵمبژارد)(?!\w))*\Z", re.I)
# Words that say no, not yet or not sure about what the same clause names.
AGAINST = re.compile(
    r"(?<!\w)(?:hate\w*|dislike\w*|ugly|worst|worse|bad|awful|terrible|horrible|wrong|sucks?|weird|dated|cheap|boring|childish|too|tired|old one|"
    r"drop|skip|kill|remove|delete|cancel|discard|undo|redo|change (?:it|this)|stop|wait|hold|out|less|nope?|sure about|thinking|looked at|"
    r"if|unless|until|till|when|once|after|before|second best|better than|over|"
    r"بشع\w*|قبيح\w*|سي[ئي]\w*|[أا]كره|[أا]سو[أا]|تعبان\w*|قديم\w*|مخزي\w*|يخزي|كلاسيك\w*|شيل\w*|[أا]حذف\w*|[أا]لغي\w*|[إا]ذا|لو|بعد ما|قبل|[أا]و|"
    r"[أا]حلى من (?!الكل|كل|الباقي|البقي[ةه])|[أا]حسن من (?!الكل|كل|الباقي|البقي[ةه])|ناشرین|خراپ\w*|ئەگەر)(?!\w)", re.I)
# A wish about a part may follow the choice: "number 2 but a lighter shadow".
A_PART = re.compile(
    r"(?<!\w)(?:buttons?|fields?|inputs?|cards?|tables?|menus?|tabs?|lists?|icons?|fonts?|type|text|headings?|titles?|colou?rs?|shades?|shadows?|corners?|"
    r"borders?|lines?|shapes?|depth|layout|spac(?:e|es|ing)|pictures?|photos?|images?|motion|background|header|footer|controls?|switch(?:es)?|"
    r"(?:ال|لل|بال|وال)?(?:[أا]زرار|زر|حقول|حقل|بطاقات|بطاق[ةه]|كروت|كارت|جدول|جداول|قائم[ةه]|قوائم|[أا]يقونات|[أا]يقون[ةه]|خط|خطوط|نص|عنوان|عناوين|"
    r"لون|[أا]لوان|ظل|ظلال|زوايا|حواف|حدود|شكل|عمق|مسافات|صور[ةه]?|حرك[ةه]|خلفي[ةه]|هيدر))(?!\w)", re.I)
# A question is no choice, with or without its mark.
ASKING = re.compile(r"\W*(?:is|are|am|do|does|did|would|will|should|shall|can|could|may|هل|شنو|ليش|ئایا)(?!\w)|.*(?<!\w)(?:is|isn't) (?:it|that|this)\W*\Z", re.I)
BUT = re.compile(r"(?<!\w)(?:but|with|بس|ولكن|لكن|مع|ويا|بەڵام|لەگەڵ)(?!\w)", re.I)


def forms_of(names, number):
    """The ways a sentence can name a direction: its number, its place in the row, its id or a name of it."""
    forms = [r"(?<![\d.,])%d(?!\d|[.,]\d)%s" % (number, COUNTED)] + [r"(?<!\w)%s(?!\w)" % re.escape(n) for n in names]
    if number <= len(ORDINALS):
        english, arabic, kurdish = ORDINALS[number - 1]
        forms += [r"(?<!\w)(?:number|option|direction|رقم) (?:%s)(?!\w)" % COUNT_WORDS[number - 1]]
        forms += [r"(?<!\w)(?:%s %s|the %s(?!\s+\w))(?!\w)" % (english, NOUN, english), r"(?<!\w)ال%s(?!\w)" % arabic, r"(?<!\w)%s(?!\w)" % kurdish]
    return forms

def choose(project, wanted, words, mix):
    import owner
    state, row = owner.spoke(project, words)
    if state == owner.NO:
        raise Refused("These are not the words of a reply of the owner. Leave --words out: the reply is on record.")
    if state == owner.YES:
        words = row.get("text") or ""
    elif words is None:
        raise UsageError("--words needs the owner's sentence, because no reply is on record here: the hooks of UIX-Map did not run.")
    data = data_of(project)
    all_of = directions(data)
    one = next((d for d in all_of if d["id"] == wanted), None)
    if not one:
        raise UsageError("There is no direction \"%s\". The directions: %s." % (wanted, ", ".join(d["id"] for d in all_of) or "none"))
    broken = [f for f in check(project) if f.level == "error"]
    if broken:
        raise Refused("Fix the directions first: look.py check shows %d errors." % len(broken))
    said = " ".join(words.translate(DIGITS).split())

    def named(direction, inside=said):
        """Where the sentence names this direction: by its number, its id or a name of it."""
        forms = forms_of(names_of(data, direction), all_of.index(direction) + 1)
        return next((m for m in (re.search(f, inside, re.I) for f in forms) if m), None)

    def refused(direction):
        """True when a clause that names it also says no to it."""
        for part in consent.CUT.split(said):
            found = named(direction, part)
            if found and (consent.NOT.search(part) or EXCEPT.search(part[:found.start()])):
                return True
        return False

    def wanted_too(direction):
        """True when a clause names it without a plain no: "garden but market" names a rival, "not market" does not."""
        return any(named(direction, part) and not consent.NOT.search(part) for part in consent.CUT.split(said))

    def taken():
        """True when the words around the name are all words of a choice, and the rest of the sentence is a wish about a part."""
        sure = False
        if ASKING.match(said):
            return False
        for part in consent.CUT.split(said):
            if re.fullmatch(r"\W*(?:no|not|nope|لا|مو|نا|نەخێر)\W*", part, re.I):
                return False
            for piece in BUT.split(part):
                found = named(one, piece)
                if found:
                    rest = piece
                    while found:
                        rest = rest[:found.start()] + " " + rest[found.end():]
                        found = named(one, rest)
                    if not TAKES.match(rest):
                        return False
                    sure = True
                elif not TAKES.match(piece):
                    other = any(named(d, piece) for d in all_of if d is not one)
                    if other and consent.NOT.search(piece):     # "number 2, not number 1"
                        continue
                    if not (other or A_PART.search(piece)) or AGAINST.search(piece) or consent.HEDGE.search(piece) or consent.REJECT.search(piece):
                        return False
        return sure

    why = consent.problem(words, names=names_of(data, one), need_yes=False)
    alone = bool(data.get("kept")) and len(all_of) == 1
    if alone:
        why = consent.problem(words, names=names_of(data, one), need_yes=True)
    if not why and refused(one):
        why = consent.NO
    if why:
        raise Refused("This is not a choice: %s. Ask the owner which direction they want." % why)
    if not alone and not named(one):
        raise Refused("The sentence does not name \"%s\", its name or its number %d. Ask the owner which direction they mean."
                      % (wanted, all_of.index(one) + 1))
    if not alone and not taken():
        raise Refused("The sentence names \"%s\" but does not clearly choose it. Ask the owner, for example: \"I choose %s\"." % (wanted, wanted))
    parts = {}
    for entry in mix:
        part, _, source = entry.partition("=")
        other = next((d for d in all_of if d["id"] == source), None)
        if part not in PARTS + AXES or not other:
            raise UsageError("--mix takes <part>=<direction>. Parts: %s." % ", ".join(PARTS + AXES))
        if not named(other) or refused(other):
            raise Refused("The sentence does not name \"%s\", so nothing is taken from it." % source)
        parts[part] = source
    more = [d["id"] for d in all_of if d is not one and d["id"] not in parts.values() and wanted_too(d)]
    if more:
        raise Refused("The sentence also names \"%s\". Give --mix for each part that is taken from it, or ask the owner which one "
                      "they mean." % "\", \"".join(more))
    # Nobody can say yes to a mix that they have not seen. It is written down, drawn as one direction more, and chosen then.
    data.pop("asked", None)
    data.pop("choice", None)
    data["asked" if parts else "choice"] = {"direction": wanted, "mix": parts, **({"said": owner.Verdict(owner.YES, "", row).proof()} if row else {"words": words}),
                      "at": uixlib.now_iso(), "date": uixlib.today(), "sha": uixlib.look_seal(data, wanted, parts, text(project, PAGE))}
    uixlib.write_json(project.path(*JSON.split("/")), data)
    return data.get("choice") or data["asked"]


def draft(project):
    """Findings D01 to D03 for look/draft.html: the one screen that is drawn before any look is chosen."""
    source, page, found = text(project, DRAFT), Page(), []
    if not source.strip():
        return [Finding("D01", "error", DRAFT, 0, "There is no draft. uixmap-stylist writes it with MODE: draft.", "")]
    page.feed(source)
    for part in ("<title", "viewport"):
        if part not in source.lower():
            found.append(Finding("D02", "error", DRAFT, 0, "The page has no %s. It must be a complete page of its own." % part.strip("<"), ""))
    for line, link in page.loads:
        found.append(Finding("D03", "error", DRAFT, line, "The page loads \"%s\". Only Google Fonts may come from the network here." % link[:80], ""))
    return found


def build(project):
    broken = [f for f in check(project) if f.level == "error"]
    if not broken:
        uixlib.write_text(project.path(*OUT.split("/")), text(project, PAGE))
    return broken


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true", help="print one JSON object")
    parser = argparse.ArgumentParser(prog="look.py", description="The look: drawn directions, the owner's choice, signs of a dated look.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", parents=[common], help="findings L01 to L12")
    commands.add_parser("build", parents=[common], help="check, then write dist/look.html")
    one = commands.add_parser("choose", parents=[common], help="save the direction the owner chose, or note a mix that must be drawn first")
    one.add_argument("--direction", required=True, metavar="ID")
    one.add_argument("--words", help="the owner's sentence, unchanged; only needed where the hooks do not run")
    one.add_argument("--mix", action="append", default=[], metavar="PART=ID", help="a part taken from another direction")
    commands.add_parser("draft", parents=[common], help="check look/draft.html, the first screen; the next build shows it on the index")
    commands.add_parser("signs", parents=[common], help="measured signs of a dated look in tokens and components")
    one = commands.add_parser("art", parents=[common], help="the ideas of this look, checked; with --style those of a style of the library")
    one.add_argument("--style", metavar="ID")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        project = None if args.command == "art" and args.style else uixlib.find_project(args.project)
        if args.command == "art":
            ideas, found = (art_of_style(args.style), []) if args.style else art(project)
            shown = {"ideas": ideas, "findings": [f._asdict() for f in found]}
            code = int(any(f.level == "error" for f in found))
            lines = told(ideas) + [uixlib.format_finding(f) for f in found] + ["%d ideas%s" % (len(ideas), "" if ideas else ": no entry yet" if any("Nobody wrote" in f.message for f in found) else ": this look is quiet, and no art reviewer is sent")]
        elif args.command == "choose":
            made = choose(project, args.direction, args.words, args.mix)
            shown, code = made, 0
            lines = ["saved: %s" % made["direction"]] if not made["mix"] else [
                "noted, not chosen yet: %s, with %s" % (made["direction"], ", ".join("%s from %s" % m for m in made["mix"].items())),
                "Next: uixmap-stylist with MODE: mix draws it as one direction more. Show it. The owner says yes to what they see."]
        elif args.command == "signs":
            seen = signs(project)
            many = len(seen) >= SIGNS
            shown, code = {"signs": seen, "dated": many}, 0
            lines = seen + ["%d signs. %s" % (len(seen), "Together they read as a dated look: compare with the chosen direction."
                                              if many else "A person must still look at the board.")]
        else:
            found = {"build": build, "draft": draft}.get(args.command, check)(project)
            if args.command == "check" and chosen(project):
                found += art(project)[1]
            errors = sum(f.level == "error" for f in found)
            shown = {"errors": errors, "warnings": len(found) - errors, "findings": [f._asdict() for f in found]}
            code = 1 if errors else 0
            lines = [uixlib.format_finding(f) for f in found]
            lines.append("wrote %s" % OUT if args.command == "build" and not errors
                         else "UIX-Map look: %(errors)d errors, %(warnings)d warnings" % shown)
    except Refused as err:
        print(err, file=sys.stderr)
        return 3
    except (UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(shown, ensure_ascii=False) if args.json else "\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
