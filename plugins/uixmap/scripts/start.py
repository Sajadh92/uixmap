"""The pages of the start of a project: what was understood, what the owner chose, the rules, the questions and the drafts.

They stand in dist/ beside the boards, wear the same look, and the index shows them from the first day. They are written
again with every build of the index, from the same files that the scripts read, so nothing here is kept twice.

    rows(project)                 what the index and the list of boards show of them
    write(project, shell, nav)    writes the pages. shell: the data of a board page, nav: the list of all boards
"""
import sys

sys.dont_write_bytecode = True

import base64
import datetime
import glob
import os
import re

import spoken
import understanding
import uixlib

ASKED_RE = re.compile(r"\b(?:T-[a-z]+|[A-Z][0-9]{1,2})(?:@[a-z][a-z0-9-]*)?(?![\w-])")
WORDS = {
    "en": {"understanding": "What we understood", "understanding_line": "Read it as the owner: what is right, what is wrong, what is missing.",
           "questions": "Questions for you", "questions_line": "Every question has our choice already. Change what you do not like.",
           "choices": "What you decided", "choices_line": "Every answer, who gave it, and everything you approved, with the time.",
           "offer": "Your rules can help others", "offer_line": "Choose the rules of this project to offer to the library of UIX-Map. We read each one before it reaches every project.", "f_change": "changes to the library", "f_offer": "project rules",
           "rules": "Rules of this design", "rules_line": "How many rules are used, the rules made for this project, and every exception.",
           "draft": "First draft", "draft_line": "One screen, drawn early to see that we understood you. It is not approved, and nothing is built on it.",
           "look": "The drawn looks", "look_line": "Different looks for your own product. Choose one, or mix them.",
           "lk_all": "The looks in short", "lk_all_line": "What each one says about the product, and what people remember of it.", "lk_drawn": "The same screen in each look", "lk_drawn_line": "A real screen of your product, drawn once for each look.",
           "lk_remember": "What stays in mind", "lk_from": "Comes from", "lk_laws": "Its laws", "lk_mix": "Mixed from", "chosen": "You chose this one", "f_looks": "looks",
           "v_auto": "We choose", "v_current": "As it is now", "v_yes": "Yes", "v_no": "No", "v_none": "None", "v_all": "All", "v_custom": "Your own", "v_new": "New", "v_keep": "Keep it", "v_later": "Later",
           "sketch": "Your sketch", "sketch_line": "What we read in your drawing, and the two drawings that came out of it.", "read": "What we read", "read_line": "Each number is a part of your drawing. Correct what is wrong before anything is drawn.",
           "reads": "It says: {t}", "unsure": "Not sure", "sk_flow": "What happens", "sk_ask": "We could not see", "sk_said": "Your words", "sk_close": "Close to your sketch", "sk_better": "Improved", "sk_drawn": "The two drawings", "sk_drawn_line": "Take one, or say what to mix from the other.", "changed": "What changed", "taken": "You chose this one", "f_parts": "parts",
           "moved": "Your design, moved here", "moved_line": "What we found in the design you had, where each thing goes, and each new board beside its original.", "mv_items": "Everything we found", "mv_thing": "What", "mv_to": "Goes to", "mv_how": "How", "mv_ask": "Questions about it",
           "mv_move": "Moves as it is", "mv_merge": "Joined with another", "mv_leave": "Does not move", "mv_later": "Later", "mv_better": "What we would improve", "mv_better_line": "Nothing of this is done. Say which ones you want.", "mv_what": "Our proposal", "mv_must": "Important: some people can not use it as it is.",
           "mv_look": "Colours, type and shapes", "mv_was": "In the original", "mv_use": "Used for", "mv_token": "Here", "mv_side_was": "Original", "mv_side_now": "New", "mv_same": "We compared both and found no difference.", "mv_fault": "Still to repair", "f_things": "things found", "f_better": "proposals", "f_unsure": "not sure",
           "s_what": "What it is", "s_who": "Who uses it", "s_tasks": "The most important tasks", "s_device": "Device and conditions",
           "s_mistake": "What a mistake costs", "s_data": "The data", "s_people": "People, roles and languages", "s_screens": "The screens",
           "s_boards": "What you may not have thought of", "s_ask": "Still not known", "s_unread": "Not read, and why",
           "profile": "How we describe it", "profile_line": "These words choose the rules that fit. Correct any that is wrong.",
           "unknown": "Not known yet", "facet": "Question", "value": "Answer", "source": "Where it comes from", "none": "None of them",
           "question": "Question", "answer": "Answer", "who": "Who decided", "said": "Your words, or the source", "user": "You", "auto": "Our proposal, you left it",
           "detected": "Found in your project", "open": "Not answered", "pending": "Your words, not turned into a value yet",
           "product": "The whole product", "approved": "What you approved", "approved_line": "Each yes belongs to exactly the version you saw.",
           "what": "What", "when": "When", "nothing_approved": "Nothing is approved yet.", "f_screens": "screens", "f_unknown": "not known yet",
           "f_answers": "answers", "f_own": "chosen by you", "f_open": "not answered", "f_approved": "approved", "f_library": "in the library",
           "f_used": "used here", "f_project": "of this project", "f_exceptions": "exceptions", "own_rules": "Rules made for this project",
           "own_rules_line": "They come from your notes and from the facts of your product.", "no_rules": "No rule of its own yet.",
           "why": "Why", "example": "Example", "exceptions": "Exceptions", "exceptions_line": "Where the design goes against a rule, and who wanted it.",
           "advice": "Our advice", "rule": "Rule", "by_board": "Rules on each board", "by_board_line": "Press a board to read its rules one by one.", "board": "Board",
           "in_use": "Rules of the library in use", "in_use_line": "Each one with the boards that follow it.", "boards": "Boards", "used": "Used", "own": "Of this project", "skipped": "Left out", "na": "Does not apply",
           "notes": "Your notes", "note": "Note", "became": "What came of it", "no_exceptions": "No exception.", "proposed": "Waiting for your answer",
           "wait": "Not decided yet"},
    "ar": {"understanding": "ما فهمناه", "understanding_line": "اقرأه بعين صاحب المشروع: ما الصحيح، وما الخطأ، وما الناقص.",
           "questions": "أسئلة لك", "questions_line": "كل سؤال مختار له جواب من عندنا. غيّر ما لا يعجبك.",
           "choices": "ما قررته", "choices_line": "كل جواب ومن أعطاه، وكل ما اعتمدته مع الوقت.",
           "offer": "قواعدك قد تفيد غيرك", "offer_line": "اختر من قواعد هذا المشروع ما تقترحه على مكتبة UIX-Map. نقرأ كل واحدة قبل أن تصل إلى كل المشاريع.", "f_change": "تعديل على المكتبة", "f_offer": "قواعد المشروع",
           "rules": "قواعد هذا التصميم", "rules_line": "كم قاعدة مستخدمة، والقواعد التي كُتبت لهذا المشروع، وكل استثناء.",
           "draft": "أول مسودة", "draft_line": "شاشة واحدة مرسومة مبكرا لنتأكد أننا فهمناك. ليست معتمدة، ولا يُبنى عليها شيء.",
           "look": "الأشكال المرسومة", "look_line": "أشكال مختلفة لمنتجك أنت. اختر واحدا، أو اخلط بينها.",
           "lk_all": "الأشكال باختصار", "lk_all_line": "ماذا يقول كل شكل عن المنتج، وما الذي يبقى منه في الذاكرة.", "lk_drawn": "الشاشة نفسها بكل شكل", "lk_drawn_line": "شاشة حقيقية من منتجك، مرسومة مرة لكل شكل.",
           "lk_remember": "ما يبقى في الذاكرة", "lk_from": "مأخوذ من", "lk_laws": "قوانينه", "lk_mix": "خليط من", "chosen": "اخترت هذا", "f_looks": "أشكال",
           "v_auto": "نختار نحن", "v_current": "كما هو الآن", "v_yes": "نعم", "v_no": "لا", "v_none": "لا شيء", "v_all": "الكل", "v_custom": "شيء خاص بك", "v_new": "جديد", "v_keep": "نُبقيه", "v_later": "لاحقا",
           "sketch": "رسمتك", "sketch_line": "ما قرأناه في رسمتك، والرسمان اللذان خرجا منها.", "read": "ما قرأناه", "read_line": "كل رقم جزء من رسمتك. صحّح الخطأ قبل أن نرسم أي شيء.",
           "reads": "مكتوب فيه: {t}", "unsure": "غير متأكدين", "sk_flow": "ماذا يحدث", "sk_ask": "ما لم نستطع رؤيته", "sk_said": "كلماتك", "sk_close": "قريب من رسمتك", "sk_better": "محسّن", "sk_drawn": "الرسمان", "sk_drawn_line": "خذ واحدا، أو قل ما الذي تأخذه من الآخر.", "changed": "ما الذي تغير", "taken": "اخترت هذا", "f_parts": "أجزاء",
           "moved": "تصميمك المنقول", "moved_line": "ما وجدناه في تصميمك السابق، وأين يذهب كل شيء، وكل لوحة جديدة بجانب أصلها.", "mv_items": "كل ما وجدناه", "mv_thing": "الشيء", "mv_to": "يذهب إلى", "mv_how": "كيف", "mv_ask": "أسئلة عنه",
           "mv_move": "ينتقل كما هو", "mv_merge": "يُدمج مع غيره", "mv_leave": "لا ينتقل", "mv_later": "لاحقا", "mv_better": "ما نقترح تحسينه", "mv_better_line": "لم ننفذ شيئا من هذا. قل لنا أيها تريد.", "mv_what": "اقتراحنا", "mv_must": "مهم: بعض الناس لا يستطيعون استخدامه كما هو.",
           "mv_look": "الألوان والخطوط والأشكال", "mv_was": "في الأصل", "mv_use": "يُستخدم في", "mv_token": "هنا", "mv_side_was": "الأصل", "mv_side_now": "الجديد", "mv_same": "قارنا الاثنين ولم نجد فرقا.", "mv_fault": "ينتظر الإصلاح", "f_things": "وجدناه", "f_better": "اقتراحات", "f_unsure": "غير متأكدين",
           "s_what": "ما هو", "s_who": "من يستخدمه", "s_tasks": "أهم المهام", "s_device": "الجهاز والظروف",
           "s_mistake": "ماذا يكلف الخطأ", "s_data": "البيانات", "s_people": "الأشخاص والأدوار واللغات", "s_screens": "الشاشات",
           "s_boards": "ما ربما لم تفكر فيه", "s_ask": "ما زلنا لا نعرفه", "s_unread": "ما لم نقرأه، والسبب",
           "profile": "كيف نصفه", "profile_line": "هذه الكلمات تختار القواعد المناسبة. صحّح أي واحدة خاطئة.",
           "unknown": "لا نعرفه بعد", "facet": "السؤال", "value": "الجواب", "source": "من أين عرفناه", "none": "لا شيء منها",
           "question": "السؤال", "answer": "الجواب", "who": "من قرر", "said": "كلماتك أو المصدر", "user": "أنت", "auto": "اقتراحنا، وأنت تركته",
           "detected": "موجود في مشروعك", "open": "بلا جواب", "pending": "كلماتك، ولم تصبح قيمة بعد",
           "product": "المنتج كله", "approved": "ما اعتمدته", "approved_line": "كل موافقة تخص النسخة التي رأيتها بالضبط.",
           "what": "ماذا", "when": "متى", "nothing_approved": "لم يُعتمد شيء بعد.", "f_screens": "شاشة", "f_unknown": "لا نعرفه بعد",
           "f_answers": "جواب", "f_own": "اخترته أنت", "f_open": "بلا جواب", "f_approved": "معتمد", "f_library": "قواعد المكتبة",
           "f_used": "مستخدمة هنا", "f_project": "خاصة بهذا المشروع", "f_exceptions": "استثناء", "own_rules": "قواعد كُتبت لهذا المشروع",
           "own_rules_line": "تأتي من ملاحظاتك ومن حقائق منتجك.", "no_rules": "لا توجد قاعدة خاصة بعد.",
           "why": "السبب", "example": "مثال", "exceptions": "الاستثناءات", "exceptions_line": "أين يخالف التصميم قاعدة، ومن أراد ذلك.",
           "advice": "نصيحتنا", "rule": "القاعدة", "by_board": "القواعد في كل لوحة", "by_board_line": "اضغط على لوحة لتقرأ قواعدها واحدة واحدة.", "board": "اللوحة",
           "in_use": "قواعد المكتبة المستخدمة", "in_use_line": "كل قاعدة ومعها اللوحات التي تتبعها.", "boards": "اللوحات", "used": "مستخدمة", "own": "خاصة بالمشروع", "skipped": "متروكة", "na": "لا تنطبق",
           "notes": "ملاحظاتك", "note": "الملاحظة", "became": "ماذا نتج عنها", "no_exceptions": "لا يوجد استثناء.", "proposed": "تنتظر جوابك",
           "wait": "لم تُقرر بعد"}}


def _json(project, *parts):
    """The object in a file of the project, or {} when it is not there or cannot be read."""
    try:
        data = uixlib.read_json(project.path(*parts))
    except (OSError, uixlib.BadJson):
        return {}
    return data if isinstance(data, dict) else {}


def _list(value):
    return [one for one in value if isinstance(one, dict)] if isinstance(value, list) else []


def _text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _when(path):
    """The time a file was written, or None."""
    if os.environ.get("UIXMAP_NOW"):
        return uixlib.now_iso() if os.path.isfile(path) else None
    try:
        return datetime.datetime.fromtimestamp(int(os.path.getmtime(path)), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OSError:
        return None


def only(name, lang):
    """A name that is written in two languages at once ("متجر | Store"): the part in this language. Any other name as it is. look.js does the same."""
    parts = [one.strip() for one in re.split(r"\s*[|·]\s*|\s+/\s+", name)] if isinstance(name, str) else []
    mine = [one for one in parts if one and bool(re.search("[\u0600-\u06ff]", one)) == (lang in ("ar", "ckb", "fa", "ur"))]
    return mine[0] if len(parts) == 2 and len(mine) == 1 else name


def origin_of(project, board):
    """The page of the drawing, or of the finished design, that a board came from."""
    for path in sorted(glob.glob(os.path.join(glob.escape(project.path("migration")), "*", "source.json"))):
        id = os.path.basename(os.path.dirname(path))
        data = _json(project, "migration", id, "source.json")
        items = (data.get("found") or {}).get("items")
        if any(one.get("to") == board and one.get("move") in ("move", "merge") for one in _list(items)):
            return {"file": "start--moved-%s.html#s-%s" % (id, _anchor(board)), "title": data.get("title") or id, "kind": "moved"}
    for path in sorted(glob.glob(os.path.join(glob.escape(project.path("sketches")), "*", "sketch.json"))):
        id = os.path.basename(os.path.dirname(path))
        data = _json(project, "sketches", id, "sketch.json")
        if data.get("board") == board and data.get("choice"):
            return {"file": "start--sketch-%s.html" % id, "title": data.get("title") or id, "kind": "sketch"}


def _anchor(board):
    return "b-" + board.replace("/", "--")


class Start:
    """What the pages are made of, read once."""

    def __init__(self, project, lang=None):
        self.project, self.config = project, _json(project, "board.config.json")
        about = self.config.get("project") if isinstance(self.config.get("project"), dict) else {}
        self.lang = lang or about.get("barLang") or "en"
        self.say = WORDS.get(self.lang, WORDS["en"])
        self.interfaces = [row for row in _list(_json(project, "interfaces.json").get("interfaces")) if isinstance(row.get("id"), str)]
        self.approvals = _list(_json(project, "approvals.json").get("approvals"))
        try:
            sets = uixlib.read_json(os.path.join(uixlib.data_dir(), "questions.catalog.json"))["sets"]
            self.questions = {one["code"]: one for questions in (sets["understanding"], sets["main"]) for one in questions}
        except (OSError, KeyError, uixlib.BadJson):
            self.questions = {}
        self.boards = {row.get("id"): row for row in _list(_json(project, "boards.json").get("boards"))}

    def side(self, id, lang=None):
        row = next((one for one in self.interfaces if one["id"] == id), {})
        return (row.get("names") or {}).get(lang or self.lang) or only(row.get("name"), lang or self.lang) or id

    def row(self, key, title=None, id=None, state="info", at=None, file=None, side=None):
        """One card of the index. state "info" is a page to read: nothing about it waits for a yes."""
        titles = {lang: words[key] + (": " + self.side(side, lang) if side else "") for lang, words in WORDS.items()} if not title else {}
        return {"id": "start/" + (id or key), "page": True, "part": "start", "kind": "start", "interface": "start",
                "title": title or titles.get(self.lang) or titles["en"], "titles": titles,
                "line": self.say[key + "_line"], "lines": {lang: words[key + "_line"] for lang, words in WORDS.items()}, "effective": state, "stale": None, "at": at,
                "file": file or "start--%s.html" % (id or key), "errors": 0, "dirty": False, "current": False, "version": 1}

    def page(self, row, sections, figures=()):
        return {"figures": [list(one) for one in figures], "sections": [one for one in sections if one]}

    # ---------------------------------------------------------------- what was understood

    def understood(self):
        for side in self.interfaces:
            path = self.project.path("understanding", side["id"] + ".md")
            text = _text(path)
            now = uixlib.understanding_hash(self.project, side["id"])
            name = "understanding/" + side["id"]
            mine = [one for one in self.approvals if one.get("id") == name]
            if not text:
                state, at = "todo", None
            elif now and uixlib.approval(self.project, self.approvals, name, now):
                state, at = "approved", mine[-1].get("at") or mine[-1].get("date")
            else:
                state, at = "stale" if mine else "proposed", _when(path)
            row = self.row("understanding", None, "understanding-" + side["id"], state, at, side=side["id"] if len(self.interfaces) > 1 else None)
            yield (row, self._understanding(row, side, text) if text else None)

    def _understanding(self, row, side, text):
        sections, unknown, screens = [], 0, 0
        for name, _, lines in understanding.parse_understanding(text)[1]:
            heads = [line.strip().lstrip("#").strip() for _, line in lines if line.lstrip().startswith("#")]
            bullets, loose = understanding._bullets(lines)
            items = [self._item(line.strip()) for number, line in lines if number in loose] + [self._item(body) for _, body in bullets]
            for one in items if name == "ask" else ():            # the id of the question is for the scripts, not a word of the sentence
                one["code"] = ASKED_RE.findall(one["text"]) + one.get("code", [])
                one["text"] = ASKED_RE.sub("", one["text"]).strip(" `,:،؛-") or one["text"]
            for one in items if name == "screens" else ():        # the same for the id of the screen: its name stands after it
                one["text"] = re.sub(r"^`[^`]+`[\s:،-]*", "", one["text"]) or one["text"]
            unknown += sum(one.get("tag") == "unknown" for one in items)
            screens += len(items) if name == "screens" else 0
            sections.append({"id": name, "title": heads[0] if heads else self.say.get("s_" + name, name), "items": items})
        profile = _json(self.project, "understanding", side["id"] + ".profile.json")
        return self.page(row, sections + [self._profile(profile)], [(screens, self.say["f_screens"]), (unknown, self.say["f_unknown"])])

    def _item(self, body):
        """A line of the file: its words, and where they come from."""
        if understanding.UNKNOWN_RE.search(body):
            return {"text": understanding.UNKNOWN_RE.sub("", body).strip(), "tag": "unknown"}
        tail = understanding.CODE_TAIL_RE.search(body)
        if not tail:
            return {"text": body}
        return {"text": body[:tail.start()].strip(), "code": [tail.group(1)] + re.findall(r"`([^`]+)`", tail.group(2))}

    def tags(self):
        try:
            return understanding.load_tags(self.project.design)
        except understanding.UserError:
            return {}

    def _profile(self, profile):
        facets = profile.get("facets") if isinstance(profile.get("facets"), dict) else {}
        vocabulary, rows = self.tags(), []
        for facet, given in facets.items():
            known = vocabulary.get(facet) or {}
            labels = {tag["key"]: tag.get(self.lang) or tag.get("en") or tag["key"] for tag in known.get("tags", [])}
            title = self._title(self.questions.get("T-" + facet), "T-" + facet)
            if not isinstance(given, dict):
                rows.append([title, {"tag": "unknown"}, ""])
            else:
                rows.append([title, ", ".join(labels.get(tag, tag) for tag in given.get("tags") or []) or self.say["none"], {"code": given.get("evidence") or ""}])
        return rows and {"id": "profile", "title": self.say["profile"], "note": self.say["profile_line"],
                         "table": {"heads": [self.say[k] for k in ("facet", "value", "source")], "rows": rows}} or None

    # ---------------------------------------------------------------- questions that wait

    def waiting(self):
        """A page of questions stays on the index until its answers are saved."""
        for path in sorted(glob.glob(os.path.join(glob.escape(self.project.path("understanding")), "questions*.json"))):
            data = _json(self.project, "understanding", os.path.basename(path))
            stem = os.path.basename(path)[:-len(".json")]
            page = self.project.path("dist", stem + ".html")
            saved = self.project.path("understanding", "answers", "%s-r%s.json" % (data.get("set"), data.get("rev")))
            if os.path.isfile(page) and not os.path.isfile(saved):
                yield self.row("questions", data.get("title"), stem, "proposed", _when(page), stem + ".html"), None

    # ---------------------------------------------------------------- what the owner decided

    def decided(self):
        answers = self.config.get("answers") if isinstance(self.config.get("answers"), dict) else {}
        project = answers.get("project") if isinstance(answers.get("project"), dict) else {}
        sides = answers.get("interfaces") if isinstance(answers.get("interfaces"), dict) else {}
        groups = [("*", self.say["product"], project)] + [(name, self.side(name), one) for name, one in sides.items() if isinstance(one, dict)]
        catalogue, by_code = {one["config"].rsplit(".", 1)[-1]: one for one in self.questions.values() if one.get("config")}, self.questions
        order, sections, all_ = list(catalogue), [], []
        for id, title, bucket in groups:
            given = {key: one for key, one in bucket.items() if isinstance(one, dict) and "source" in one}
            rows = [self._answer(catalogue.get(key), key, given[key]) for key in sorted(given, key=lambda k: order.index(k) if k in order else 99)]
            all_ += given.values()
            if rows:
                sections.append({"id": "a-" + (id if id != "*" else "all"), "title": title,
                                 "table": {"heads": [self.say[k] for k in ("question", "answer", "who", "said")], "rows": rows}})
        waiting = [(qid, "") for qid in answers.get("unanswered") or []] + [(one.get("q"), one.get("text")) for one in _list(answers.get("pending"))]
        if waiting:
            rows = [[self._title(by_code.get(str(qid).split("@")[0]), str(qid)) + (" · " + self.side(str(qid).split("@")[1]) if "@" in str(qid) else ""),
                     {"text": text, "note": self.say["pending"]} if text else {"tag": "open"}] for qid, text in waiting]
            sections.append({"id": "open", "title": self.say["open"], "table": {"heads": [self.say["question"], self.say["answer"]], "rows": rows}})
        newest = {one["id"]: one for one in self.approvals if isinstance(one.get("id"), str)}
        yes = [[self._name(id), "`%s`" % id, {"time": one.get("at") or one.get("date") or ""}] for id, one in reversed(list(newest.items()))]
        sections.append(dict({"id": "approved", "title": self.say["approved"], "note": self.say["approved_line"]},
                             **({"table": {"heads": [self.say["what"], "ID", self.say["when"]], "rows": yes}} if yes else {"text": self.say["nothing_approved"]})))
        times = [one.get("at") or one.get("date") for one in self.approvals] + [_when(p) for p in glob.glob(os.path.join(glob.escape(self.project.path("understanding", "answers")), "*.json"))]
        row = self.row("choices", state="info" if all_ or newest else "todo", at=max(filter(None, times), default=None))
        asked = [(len(all_), self.say["f_answers"]), (sum(one["source"] == "user" for one in all_), self.say["f_own"]), (len(waiting), self.say["f_open"])]
        return row, self.page(row, sections, (asked if all_ or waiting else []) + [(len(newest), self.say["f_approved"])]) if all_ or newest else None

    def _title(self, question, fallback):
        title = (question or {}).get("title") or {}
        facet = self.tags().get(fallback[2:].split("@")[0]) if fallback.startswith("T-") else None
        return title.get(self.lang) or title.get("en") or (facet or {}).get("question") or fallback

    def _answer(self, question, key, entry):
        labels = {one["key"]: one["label"].get(self.lang) or one["label"].get("en") for one in (question or {}).get("options", [])}
        values = entry.get("value") if isinstance(entry.get("value"), list) else [entry.get("value")]
        detail = entry.get("detail")
        shown = ", ".join(labels.get(one) or self.say.get("v_%s" % one) or str(one).replace("_", " ") for one in values if one != "custom")
        extra = ", ".join(str(one) for one in detail.values()) if isinstance(detail, dict) else ""
        return [self._title(question, key), {"text": shown or extra, "code": extra if shown and extra else ""},
                self.say.get(entry.get("source"), entry.get("source") or ""), entry.get("said") or {"code": entry.get("evidence") or ""}]

    def _name(self, id):
        if id.startswith("understanding/"):
            return "%s: %s" % (self.say["understanding"], self.side(id.split("/", 1)[1]))
        board = self.boards.get(id)
        if board:
            return (board.get("titles") or {}).get(self.lang) or board.get("title") or id
        return self.say["rule"] if id.startswith("rule:") else self.say["exceptions"] if id.startswith("exception:") else id

    # ---------------------------------------------------------------- rules

    def _to_rules(self, id):
        """The name of a board as a link to the rules on its own page. A board with no page is only a name."""
        board = self.boards.get(id)
        there = board and os.path.isfile(self.project.path("dist", uixlib.board_file(board)))
        return dict({"text": self._name(id)}, **({"href": uixlib.board_file(board) + "#rules"} if there else {}))

    def _used(self, one):
        """How many rules a board uses. A board nobody began uses none yet: what the base boards hand down is applied to nothing."""
        board = self.boards.get(one.get("board") or one.get("id") or "") or {}
        return 0 if board.get("status") == "todo" else sum(one.get(k) or 0 for k in ("applied", "inherited", "kept"))

    def ruled(self, totals):
        """totals: what `rules.py totals` says, or None when no rule was looked at yet."""
        given = totals or {}
        own, waivers, notes = _list(given.get("project_rules")), _list(_json(self.project, "rules", "waivers.json").get("waivers")), _list(_json(self.project, "rules", "notes.json").get("notes"))
        live = [one for one in waivers if one.get("status") != "closed"]
        used = bool(given.get("used") or own or live or notes)
        times = [_when(p) for p in glob.glob(os.path.join(glob.escape(self.project.path("rules")), "*.json"))]
        row = self.row("rules", state="info" if used else "todo", at=max(filter(None, times), default=None) if used else None)
        if not used:
            return row, None
        cards = [{"id": one["id"], "code": one["id"], "title": one.get("name") or "", "tag": "proposed" if one.get("status") == "proposed" else None,
                  "text": one.get("text") or "", "facts": [[self.say["why"], one.get("why") or ""]]} for one in own]
        rows = [[", ".join(one.get("rules") or []) or one.get("check") or self.say["advice"], one.get("reason") or "", one.get("advice") or one.get("target") or "",
                 self._name(one["where"]) if one.get("where") in self.boards else self.side(one["where"]) if one.get("where") else self.say["product"]] for one in live]
        boards = [[self._to_rules(one.get("board") or one.get("id") or ""), str(self._used(one)), str(one.get("skipped", "")), str(one.get("na", "")), str(one.get("project", ""))]
                  for one in _list(given.get("boards"))]
        language = "ar" if self.lang == "ar" else "en"
        library = [[{"text": one.get(language) or "", "code": one["id"]}, {"links": [self._to_rules(id) for id in one.get("boards") or []]}]
                   for one in _list(given.get("used_rules"))]
        heard = [[one.get("words") or "", " ".join(filter(None, [one.get("ref"), one.get("explain")])) or self.say["wait"], {"time": one.get("date") or ""}] for one in notes]
        sections = [
            dict({"id": "own", "title": self.say["own_rules"], "note": self.say["own_rules_line"]}, **({"cards": cards} if cards else {"text": self.say["no_rules"]})),
            dict({"id": "exceptions", "title": self.say["exceptions"], "note": self.say["exceptions_line"]},
                 **({"table": {"heads": [self.say["rule"], self.say["why"], self.say["advice"], self.say["board"]], "rows": rows}} if rows else {"text": self.say["no_exceptions"]})),
            boards and {"id": "boards", "title": self.say["by_board"], "note": self.say["by_board_line"], "table": {"heads": [self.say[k] for k in ("board", "used", "skipped", "na", "own")], "rows": boards}},
            library and {"id": "library", "title": self.say["in_use"], "note": self.say["in_use_line"], "table": {"heads": [self.say["rule"], self.say["boards"]], "rows": library}},
            heard and {"id": "notes", "title": self.say["notes"], "table": {"heads": [self.say["note"], self.say["became"], self.say["when"]], "rows": heard}}]
        return row, self.page(row, sections, [(given.get("library") or 0, self.say["f_library"]), (given.get("used") or 0, self.say["f_used"]),
                                              (len(own), self.say["f_project"]), (len(live), self.say["f_exceptions"])])

    # ---------------------------------------------------------------- what the owner may offer to the library

    def offer(self, totals):
        """A page of its own, outside the numbers and the approvals: the rules of this project, to choose from and to send on GitHub.
        It holds the rule, its reason and where it fits. The name of a board groups them here and is never in the text that is sent."""
        rules, language = offered(totals), "ar" if self.lang == "ar" else "en"
        labels = {}
        for facet in _list(uixlib.read_json(os.path.join(uixlib.data_dir(), "tags.json")).get("facets")):
            labels.update({(facet["key"], tag["key"]): tag.get(language) or tag["key"] for tag in _list(facet.get("tags"))})
        said = lambda given: [labels.get((facet, one), one) for facet, tags in (given or {}).items() for one in (tags if isinstance(tags, list) else [tags]) if isinstance(one, str)]
        where = lambda one: (one.get("first_board") or one.get("where") or "") if (one.get("first_board") or one.get("where")) in self.boards else ""
        row = self.row("offer")
        cards = [{"id": one["id"], "name": one.get("name") or "", "text": one.get("text") or "", "why": one.get("why") or "", "over": [x for x in one.get("overrides") or [] if isinstance(x, str)],
                  "about": said(one.get("about")), "when": said(one.get("when")), "suits": said(one.get("suits")), "group": where(one), "from": self._name(where(one)) if where(one) else self.say["product"]} for one in rules]
        changes = len([one for one in cards if one["over"]])
        return row, dict(self.page(row, [], [(len(cards), self.say["f_offer"])] + ([(changes, self.say["f_change"])] if changes else [])), rules=cards)

    # ---------------------------------------------------------------- what is drawn before the boards

    def drawn(self):
        choice = _json(self.project, "look", "look.json").get("choice")
        choice = choice if isinstance(choice, dict) and choice.get("direction") else None
        draft = self.project.path("look", "draft.html")
        if os.path.isfile(draft) and not choice:            # the chosen look takes its place
            row = self.row("draft", state="wip", at=_when(draft))
            yield row, self.page(row, [{"id": "draft", "title": self.say["draft"], "plain": True, "frame": _text(draft)}])
        page = self.project.path("dist", "look.html")
        if os.path.isfile(page):
            row = self.row("look", state="approved" if choice else "proposed", at=(choice.get("at") or choice.get("date")) if choice else _when(page))
            yield row, self._looks(row, _json(self.project, "look", "look.json"), choice or {}, _text(page))

    def said(self, value):
        """A text in one language, or the one of this page out of several."""
        return value if isinstance(value, str) else value.get(self.lang) or value.get("en") or next((one for one in value.values() if one), "") if isinstance(value, dict) else ""

    def _looks(self, row, data, choice, drawn):
        """What each look says, then the page that draws them all."""
        cards, names = [], {one["id"]: self.said(one.get("name")) or one["id"] for one in _list(data.get("directions")) if one.get("id")}
        for one in _list(data.get("directions")):
            if one.get("id") in names:
                laws = one["laws"] if isinstance(one.get("laws"), list) else []
                mix = [names.get(name, str(name)) for name in one.get("mix_of") or []] if isinstance(one.get("mix_of"), list) else []
                cards.append({"id": one["id"], "code": str(len(cards) + 1), "title": names[one["id"]], "text": self.said(one.get("idea")), "tag": "chosen" if one["id"] == choice.get("direction") else None,
                              "facts": [[self.say["lk_remember"], self.said(one.get("remember"))], [self.say["lk_laws"], " ".join(filter(None, map(self.said, laws)))], [self.say["lk_mix"], ", ".join(mix)]]})
        words = [{"id": "words", "title": self.say["sk_said"], "items": [{"text": choice["words"]}]}] if choice.get("words") else []
        return self.page(row, [cards and {"id": "looks", "title": self.say["lk_all"], "note": self.say["lk_all_line"], "cards": cards}] + words +
                         [{"id": "drawn", "title": self.say["lk_drawn"], "note": self.say["lk_drawn_line"], "frame": drawn}], [(len(cards), self.say["f_looks"])])

    def sketched(self):
        """Each drawing of the owner: the picture with its numbers, then the two drawings beside it."""
        for path in sorted(glob.glob(os.path.join(glob.escape(self.project.path("sketches")), "*", "sketch.json"))):
            folder, id = os.path.dirname(path), os.path.basename(os.path.dirname(path))
            data = _json(self.project, "sketches", id, "sketch.json")
            try:
                with open(os.path.join(folder, os.path.basename(str(data.get("picture")))), "rb") as fh:
                    raw = fh.read()
            except OSError:
                continue
            kind = {"jpg": "jpeg"}.get(str(data["picture"]).rsplit(".", 1)[-1], str(data["picture"]).rsplit(".", 1)[-1])
            picture = {"uri": "data:image/%s;base64,%s" % (kind, base64.b64encode(raw).decode("ascii")), "alt": data.get("title") or id}
            reading, drafts, choice = data.get("reading") or {}, data.get("drafts") or {}, data.get("choice") or {}
            parts = _list(reading.get("parts"))
            items = [{"text": one.get("is") or "", "note": self.say["reads"].replace("{t}", one["reads"]) if one.get("reads") else None, "ask": one.get("ask") or None,
                      "tag": None if one.get("sure") is True else "unsure"} for one in parts]
            sections = [{"id": "read", "title": self.say["read"], "note": reading.get("lead") or self.say["read_line"], "items": items, "numbers": True,
                         "picture": dict(picture, marks=[{"box": one.get("box"), "sure": one.get("sure") is True} for one in parts])}]
            for name, key in (("said", "sk_said"), ("flow", "sk_flow"), ("ask", "sk_ask")):
                lines = [data["said"]] if name == "said" and data.get("said") else reading.get(name) or [] if name != "said" else []
                if lines:
                    sections.append({"id": name, "title": self.say[key], "items": [{"text": str(one)} for one in lines]})
            if drafts:
                shown = [(name, drafts.get(name) or {}) for name in ("close", "better")]
                changes = [[c.get("what") or "", c.get("why") or ""] for _, one in shown for c in _list(one.get("changes"))]
                sections.append(dict({"id": "drawn", "title": self.say["sk_drawn"], "note": self.say["sk_drawn_line"], "narrow": reading.get("screen") == "phone",
                                      "compare": [{"title": self.say["sketch"], "picture": picture}] + [
                                          {"title": self.say["sk_" + name], "note": one.get("line") or None, "taken": self.say["taken"] if choice.get("draft") == name else None,
                                           "frame": _text(os.path.join(folder, name + ".html"))} for name, one in shown]},
                                     **({"table": {"heads": [self.say["changed"], self.say["why"]], "rows": changes}} if changes else {})))
            state = "approved" if choice else "proposed" if reading else "wip"
            row = self.row("sketch", id="sketch-" + id, state=state, at=choice.get("at") or data.get("at"))
            row["title"] = "%s: %s" % (self.say["sketch"], data.get("title") or id)
            row["titles"] = {lang: "%s: %s" % (words["sketch"], data.get("title") or id) for lang, words in WORDS.items()}
            yield row, self.page(row, sections, [(len(parts), self.say["f_parts"]), (sum(one.get("sure") is not True for one in parts), self.say["f_unsure"])])

    def moved(self):
        """Each finished design that came in: what was found in it, where it goes, and each board beside its original."""
        for path in sorted(glob.glob(os.path.join(glob.escape(self.project.path("migration")), "*", "source.json"))):
            folder, id = os.path.dirname(path), os.path.basename(os.path.dirname(path))
            data = _json(self.project, "migration", id, "source.json")
            found = data.get("found") or {}
            items, unknown, better = _list(found.get("items")), _list(found.get("unknown")), _list(found.get("better"))
            if not items:
                continue
            names, done = {one["id"]: one.get("name") or one["id"] for one in items}, 0
            sections = []
            if unknown:
                sections.append({"id": "ask", "title": self.say["mv_ask"], "table": {"heads": [self.say["mv_thing"], self.say["question"]],
                                                                                              "rows": [[one.get("what") or "", one.get("ask") or ""] for one in unknown]}})
            if better:
                sections.append({"id": "better", "title": self.say["mv_better"], "note": self.say["mv_better_line"],
                                 "table": {"heads": [self.say[k] for k in ("mv_thing", "mv_what", "why")], "rows": [
                                     [names.get(one.get("item"), ""), one.get("what") or "", {"text": one.get("why") or "", "code": one.get("rule") or "", "note": self.say["mv_must"] if one.get("must") else None}] for one in sorted(better, key=lambda one: not one.get("must"))]}})
            boards = list(dict.fromkeys(one["to"] for one in items if one.get("move") in ("move", "merge")))
            for board in boards:
                mine = [one for one in items if one.get("to") == board and one.get("move") in ("move", "merge")]
                pairs = [cell for one in mine for cell in self._pair(folder, one, (data.get("pictures") or {}).get(one["id"]) or {})]
                seen = _json(self.project, "migration", id, "compare", board.replace("/", "--") + ".json")
                state = (self.boards.get(board) or {}).get("status")
                done += state == "approved" and bool(seen) and not any(one.get("is") == "fault" for one in _list(seen.get("rows")))
                if not pairs and not seen:
                    continue
                rows = [[names.get(one.get("item"), ""), one.get("what") or "", one.get("why") or self.say["mv_fault"]] for one in _list(seen.get("rows"))]
                sections.append(dict({"id": _anchor(board), "title": self._name(board), "note": self.say["mv_same"] if seen and not rows else None, "compare": pairs, "pairs": True},
                                     **({"table": {"heads": [self.say[k] for k in ("mv_thing", "changed", "why")], "rows": rows}} if rows else {})))
            moves = [[one.get("name") or one["id"], {"code": (one.get("where") or [])[:3]}, self._to(one), {"text": self.say["mv_" + one["move"]], "note": one.get("why")}] for one in items if one.get("move")]
            sections.append({"id": "items", "title": self.say["mv_items"], "note": found.get("lead"), "table": {"heads": [self.say[k] for k in ("mv_thing", "source", "mv_to", "mv_how")], "rows": moves}})
            looks = [[{"code": one.get("was") or ""}, one.get("is") or "", {"token": one["to"]} if one.get("to") else one.get("why") or ""] for one in _list(found.get("look"))]
            if looks:
                sections.append({"id": "look", "title": self.say["mv_look"], "table": {"heads": [self.say[k] for k in ("mv_was", "mv_use", "mv_token")], "rows": looks}})
            state = "approved" if boards and done == len(boards) else "wip" if data.get("confirmed") else "proposed"
            row = self.row("moved", id="moved-" + id, state=state, at=(data.get("confirmed") or {}).get("at") or data.get("at"))
            row["title"] = "%s: %s" % (self.say["moved"], data.get("title") or id)
            row["titles"] = {lang: "%s: %s" % (words["moved"], data.get("title") or id) for lang, words in WORDS.items()}
            yield row, self.page(row, sections, [(len(items), self.say["f_things"]), (len(boards), self.say["boards"]), (done, self.say["f_approved"]),
                                                                     (len(unknown), self.say["f_unknown"]), (len(better), self.say["f_better"])])

    def _to(self, item):
        board = self.boards.get(item.get("to"))
        there = board and os.path.isfile(self.project.path("dist", uixlib.board_file(board)))
        return {"text": self._name(item["to"]), "href": uixlib.board_file(board)} if there else {"code": item["to"]} if item.get("to") else ""

    def _pair(self, folder, item, shown):
        """The original and the new one of a thing, as far as there are pictures."""
        for side in ("was", "now"):
            one = shown.get(side) or {}
            try:
                with open(os.path.join(folder, "pictures", os.path.basename(str(one.get("file")))), "rb") as fh:
                    raw = fh.read()
            except OSError:
                continue
            kind = str(one["file"]).rsplit(".", 1)[-1]
            title = "%s: %s" % (self.say["mv_side_" + side], item.get("name") or item["id"])
            yield {"title": title, "note": one.get("note"), "picture": {"uri": "data:image/%s;base64,%s" % ({"jpg": "jpeg"}.get(kind, kind), base64.b64encode(raw).decode("ascii")), "alt": title}}

    def all(self, totals=None):
        return list(self.understood()) + list(self.drawn()) + list(self.sketched()) + list(self.moved()) + list(self.waiting()) + [self.decided(), self.ruled(totals)]


MEDIA = ("uri", "frame")            # pictures and drawn pages: large, and the same in both languages


def render(row, shell, nav, pages):
    """One page of the start. pages: {language: {"figures", "sections"}}."""
    media = []

    def lift(value):
        if isinstance(value, dict):
            return {key: _keep(media, one) if key in MEDIA and isinstance(one, str) else lift(one) for key, one in value.items()}
        return [lift(one) for one in value] if isinstance(value, list) else value
    mine = lambda one: dict(one, current=one["id"] == row["id"])
    data = {"v": 1, "project": shell["project"], "bar": shell["bar"], "bars": shell["bars"], "devices": shell["devices"], "row": row["id"], **({} if any(one["id"] == row["id"] for one in nav["first"]) else {"own": row}),
            "nav": dict(nav, first=[mine(one) for one in nav["first"]], boards=[mine(one) for one in nav["boards"]]), "pages": lift(pages), "media": media}
    folder = os.path.join(uixlib.assets_dir(), "shell")
    ours = lambda *names: "\n".join(_text(os.path.join(folder, name)) for name in names)
    fill = {"CSS": ours("font.css", "look.css", "shell.css", "doc.css"), "LOOK": ours("look.js", "read.js", "devices.js", "panel.js"), "PAGE": ours("selfcheck.js", *(["offer.js"] if row["id"] == "start/offer" else []), "doc.js"), "DATA": uixlib.script_json(data)}
    return re.sub(r"__UIXDOC_(CSS|LOOK|PAGE|DATA)__", lambda m: fill[m.group(1)], ours("doc.html"))


def offered(totals):
    """The rules of the project that are in use, so they can be offered to the library."""
    return [one for one in _list((totals or {}).get("project_rules")) if one.get("status") != "proposed" and one.get("text")]


def _keep(media, text):
    if text not in media:
        media.append(text)
    return media.index(text)


def rows(project, totals=None):
    return [row for row, _ in Start(project).all(totals)]


def _pages(project, totals=None, langs=None):
    """{language: {id: (row, page)}} in the languages of the boards, each page with the words of the project in its language."""
    config, words = _json(project, "board.config.json"), spoken.table(project)
    return {lang: {row["id"]: (row, spoken.say(page, words, lang) if page else page) for row, page in Start(project, lang).all(totals)} for lang in langs or spoken.offered(config, words)}


def lost(project, langs=None):
    """[(text, language)]: what would stand on these pages in the wrong language."""
    first = (_json(project, "board.config.json").get("project") or {}).get("barLang") or "en"
    return list(dict.fromkeys(pair for lang, pages in _pages(project, langs=langs).items() for _, page in pages.values() if page for pair in spoken.lost(page, {}, [lang], first)))


def write(project, shell, nav, totals=None):
    """Write the pages whose content changed, and take away those that have no source any more."""
    kept, every = set(), _pages(project, totals)
    if offered(totals) and not _json(project, "board.config.json").get("demo"):
        for lang, pages in every.items():
            row, page = Start(project, lang).offer(totals)
            pages[row["id"]] = (row, spoken.say(page, spoken.table(project), lang))
    first = list(every)[0]
    for id, (row, page) in every[first].items():
        if page:
            kept.add(row["file"])
            path, text = project.path("dist", row["file"]), render(row, shell, nav, {lang: every[lang][id][1] for lang in every})
            if _text(path) != text:
                uixlib.write_text(path, text)
    for path in glob.glob(os.path.join(glob.escape(project.path("dist")), "start--*.html")):
        if os.path.basename(path) not in kept:
            os.unlink(path)
