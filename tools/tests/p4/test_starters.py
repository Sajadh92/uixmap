"""P4 task C: the 20 component starters and the 3 page starters (docs/plan/build/p4-base-boards.md, 4 and 7.3).

Run: python3 -m unittest discover -s tools/tests/p4 -p 'test_*.py' -v
Look: python3 tools/tests/p4/test_starters.py --make <empty folder>  (writes the project of the last tests)
"""
import sys

sys.dont_write_bytecode = True

import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

STARTERS = os.path.join(h.PLUGIN, "templates", "starters")
COMPONENTS = ("alert app-header badge button card checkbox dialog field icon-button menu nav-menu pagination search-field "
              "select sheet state-box switch table tabs toast").split()
TEMPLATES = ["auth-page", "form-page", "list-page"]
FORCED = ("hover", "focus", "pressed", "disabled")
INTERACTIVE = ("app-header button card checkbox dialog field icon-button menu nav-menu pagination search-field select "
               "sheet switch table tabs").split()
FIELDS = ("checkbox", "field", "select")
WAITS = ("button", "card", "dialog", "icon-button", "pagination", "search-field", "switch", "table")
PSEUDO = {"hover": ":hover", "focus": ":focus-visible", "pressed": ":active", "disabled": ":disabled", "checked": ":checked",
          "on": ":checked", "mixed": ":indeterminate", "error": 'aria-invalid="true"', "disabled-2": 'aria-disabled="true"'}
ICONS = {  # simple shapes of the test project only; no starter ships a drawing
    "chevron-down": "M6 9l6 6 6-6", "chevron-end": "M9 6l6 6-6 6", "arrow-up": "M12 19V5M6 11l6-6 6 6",
    "arrow-back": "M19 12H5M11 6l-6 6 6 6", "sort": "M8 9l4-4 4 4M8 15l4 4 4-4", "close": "M6 6l12 12M18 6L6 18",
    "search": "M11 5a6 6 0 100 12 6 6 0 000-12M16 16l4 4", "check": "M5 12l5 5 9-10", "minus": "M6 12h12",
    "more": "M12 4a1 1 0 100 2 1 1 0 000-2M12 11a1 1 0 100 2 1 1 0 000-2M12 18a1 1 0 100 2 1 1 0 000-2", "info": "M12 3a9 9 0 100 18 9 9 0 000-18M12 11v6M12 7v1",
    "success": "M12 3a9 9 0 100 18 9 9 0 000-18M8 12l3 3 5-6", "warning": "M12 4L3 20h18zM12 10v5M12 17v1",
    "error": "M12 3a9 9 0 100 18 9 9 0 000-18M9 9l6 6M15 9l-6 6", "box": "M4 8l8-4 8 4v8l-8 4-8-4zM4 8l8 4 8-4M12 12v8"}
TEXTS = {  # key: English, Arabic, Kurdish
    "c.alert.close": ("Close the message", "إغلاق الرسالة", "داخستنی پەیام"),
    "c.alert.danger": ("Error", "خطأ", "هەڵە"),
    "c.alert.info": ("Note", "ملاحظة", "تێبینی"),
    "c.alert.success": ("Done", "تم", "تەواو"),
    "c.alert.warning": ("Warning", "تنبيه", "ئاگاداری"),
    "c.app-header.back": ("Back", "رجوع", "گەڕانەوە"),
    "c.app-header.skip": ("Skip to the content", "الانتقال إلى المحتوى", "بڕۆ بۆ ناوەڕۆک"),
    "c.badge.count": ("{n} new", "الجديد: {n}", "{n} نوێ"),
    "c.button.loading": ("Please wait", "يرجى الانتظار", "تکایە چاوەڕێ بە"),
    "c.card.loading": ("Loading", "جارٍ التحميل", "بار دەکرێت"),
    "c.card.off": ("Not available now", "غير متاح الآن", "ئێستا بەردەست نییە"),
    "c.card.selected": ("Selected", "تم اختياره", "هەڵبژێردراوە"),
    "c.checkbox.wrong": ("Please tick this box", "يرجى تحديد هذا المربع", "تکایە ئەم خانەیە دیاری بکە"),
    "c.dialog.cancel": ("Cancel", "إلغاء", "پاشگەزبوونەوە"),
    "c.dialog.close": ("Close", "إغلاق", "داخستن"),
    "c.field.hide": ("Hide", "إخفاء", "شاردنەوە"),
    "c.field.optional": ("(optional)", "(اختياري)", "(ئارەزوومەندانە)"),
    "c.field.show": ("Show", "إظهار", "پیشاندان"),
    "c.field.wrong": ("Check this answer", "راجع هذه الإجابة", "ئەم وەڵامە بپشکنە"),
    "c.icon-button.loading": ("Please wait", "يرجى الانتظار", "تکایە چاوەڕێ بە"),
    "c.menu.label": ("More actions", "إجراءات أخرى", "کرداری زیاتر"),
    "c.nav-menu.count": ("{n} new", "الجديد: {n}", "{n} نوێ"),
    "c.nav-menu.label": ("Main menu", "القائمة الرئيسية", "لیستی سەرەکی"),
    "c.pagination.after": ("Next page", "الصفحة التالية", "پەڕەی داهاتوو"),
    "c.pagination.before": ("Previous page", "الصفحة السابقة", "پەڕەی پێشوو"),
    "c.pagination.label": ("Pages", "الصفحات", "پەڕەکان"),
    "c.pagination.loading": ("Loading the page", "جارٍ تحميل الصفحة", "پەڕەکە بار دەکرێت"),
    "c.pagination.now": ("Page {n} of {total}", "الصفحة {n} من {total}", "پەڕەی {n} لە {total}"),
    "c.pagination.page": ("Page {n}", "الصفحة {n}", "پەڕەی {n}"),
    "c.search-field.clear": ("Clear the search", "مسح البحث", "سڕینەوەی گەڕان"),
    "c.search-field.label": ("Search", "بحث", "گەڕان"),
    "c.search-field.loading": ("Searching", "جارٍ البحث", "دەگەڕێت"),
    "c.select.choose": ("Choose", "اختر", "هەڵبژێرە"),
    "c.select.none": ("Not chosen", "لم يتم الاختيار", "هەڵنەبژێردراوە"),
    "c.select.optional": ("(optional)", "(اختياري)", "(ئارەزوومەندانە)"),
    "c.select.wrong": ("Choose an answer", "اختر إجابة", "وەڵامێک هەڵبژێرە"),
    "c.sheet.close": ("Close", "إغلاق", "داخستن"),
    "c.state-box.denied": ("You cannot open this page", "لا يمكنك فتح هذه الصفحة", "ناتوانیت ئەم پەڕەیە بکەیتەوە"),
    "c.state-box.denied.text": ("Ask your manager for access.", "اطلب الإذن من مديرك.", "داوای مۆڵەت لە بەڕێوەبەرەکەت بکە."),
    "c.state-box.empty": ("Nothing here yet", "لا يوجد شيء هنا بعد", "هێشتا هیچ شتێک لێرە نییە"),
    "c.state-box.empty.text": ("New items will show here.", "ستظهر العناصر الجديدة هنا.", "شتە نوێیەکان لێرە دەردەکەون."),
    "c.state-box.error": ("We could not load this", "تعذر تحميل هذا المحتوى", "نەتوانرا ئەمە بار بکرێت"),
    "c.state-box.error.text": ("Check your connection, then try again.", "تحقق من الاتصال ثم حاول مرة أخرى.",
                               "پەیوەندییەکەت بپشکنە، پاشان دووبارە هەوڵ بدەرەوە."),
    "c.state-box.first": ("Start here", "ابدأ من هنا", "لێرەوە دەست پێ بکە"),
    "c.state-box.first.text": ("Add the first item to begin.", "أضف أول عنصر للبدء.", "یەکەم شت زیاد بکە بۆ دەستپێکردن."),
    "c.state-box.loading": ("Loading", "جارٍ التحميل", "بار دەکرێت"),
    "c.state-box.none": ("No results", "لا توجد نتائج", "هیچ ئەنجامێک نییە"),
    "c.state-box.none.text": ("Try another word or remove a filter.", "جرب كلمة أخرى أو أزل أحد عوامل التصفية.",
                              "وشەیەکی تر تاقی بکەرەوە یان پاڵێوێک لاببە."),
    "c.state-box.offline": ("You are offline", "أنت غير متصل بالإنترنت", "تۆ ئۆفلاینیت"),
    "c.state-box.offline.text": ("We will load this when you are back.", "سنحمّل المحتوى عند عودة الاتصال.",
                                 "کاتێک پەیوەندی گەڕایەوە ئەمە بار دەکەین."),
    "c.switch.loading": ("Saving", "جارٍ الحفظ", "پاشەکەوت دەکرێت"),
    "c.switch.off": ("Off", "متوقف", "ناچالاک"),
    "c.switch.on": ("On", "مفعّل", "چالاک"),
    "c.table.actions": ("Actions", "الإجراءات", "کردارەکان"),
    "c.table.all": ("Select all rows", "اختيار كل الصفوف", "هەموو ڕیزەکان هەڵبژێرە"),
    "c.table.loading": ("Loading", "جارٍ التحميل", "بار دەکرێت"),
    "c.table.pick": ("Select {name}", "اختيار {name}", "{name} هەڵبژێرە"),
    "c.table.picked": ("Selected: {n}", "تم اختيار: {n}", "هەڵبژێردراو: {n}"),
    "c.table.sorted": ("Sorted by {name}", "تم الترتيب حسب {name}", "ڕیزکرا بەپێی {name}"),
    "c.tabs.label": ("Sections", "الأقسام", "بەشەکان"),
    "c.toast.close": ("Close the message", "إغلاق الرسالة", "داخستنی پەیام"),
    "t.auth-page.error": ("These details are not right", "البيانات غير صحيحة", "ئەم زانیارییانە ڕاست نین"),
    "t.auth-page.expired": ("This code no longer works", "انتهت صلاحية الرمز", "ئەم کۆدە بەسەرچووە"),
    "t.auth-page.locked": ("This account is locked for now", "هذا الحساب مقفل مؤقتًا", "ئەم هەژمارە بۆ ماوەیەک داخراوە"),
    "t.auth-page.sent": ("We sent you a code", "أرسلنا إليك رمزًا", "کۆدێکمان بۆ ناردیت"),
    "t.form-page.cancel": ("Cancel", "إلغاء", "پاشگەزبوونەوە"),
    "t.form-page.create": ("Create", "إنشاء", "دروستکردن"),
    "t.form-page.error": ("Some answers need a fix", "بعض الإجابات تحتاج إلى تصحيح", "هەندێک وەڵام پێویستی بە چاککردنە"),
    "t.form-page.failed": ("We could not save", "تعذر الحفظ", "نەتوانرا پاشەکەوت بکرێت"),
    "t.form-page.failed.text": ("What you wrote is still here. Try again.", "ما كتبته ما زال هنا. حاول مرة أخرى.",
                                "ئەوەی نووسیوتە هێشتا لێرەیە. دووبارە هەوڵ بدەرەوە."),
    "t.form-page.readonly": ("You can read this page but not change it.", "يمكنك قراءة هذه الصفحة دون تغييرها.",
                             "دەتوانیت ئەم پەڕەیە بخوێنیتەوە بەڵام ناتوانیت بیگۆڕیت."),
    "t.form-page.save": ("Save", "حفظ", "پاشەکەوتکردن"),
    "t.form-page.saved": ("Saved", "تم الحفظ", "پاشەکەوت کرا"),
    "t.list-page.again": ("Try again", "حاول مرة أخرى", "دووبارە هەوڵ بدەرەوە"),
    "t.list-page.bulk": ("Actions for the selected rows", "إجراءات الصفوف المختارة", "کردارەکانی ڕیزە هەڵبژێردراوەکان"),
    "t.list-page.clear": ("Remove the filters", "إزالة عوامل التصفية", "پاڵێوەکان لاببە"),
    # the texts of the test pages
    "x.title": ("Products", "المنتجات", "بەرهەمەکان"),
    "x.note": ("What you sell today", "ما تبيعه اليوم", "ئەوەی ئەمڕۆ دەیفرۆشیت"),
    "x.name": ("Name", "الاسم", "ناو"),
    "x.price": ("Price", "السعر", "نرخ"),
    "x.code": ("Code", "الرمز", "کۆد"),
    "x.stock": ("In stock", "المتوفر", "لە کۆگا"),
    "x.add": ("Add a product", "إضافة منتج", "بەرهەم زیاد بکە"),
    "x.edit": ("Edit", "تعديل", "دەستکاری"),
    "x.delete": ("Delete", "حذف", "سڕینەوە"),
    "x.send": ("Send", "إرسال", "ناردن"),
    "x.email": ("Email", "البريد الإلكتروني", "ئیمەیڵ"),
    "x.password": ("Password", "كلمة المرور", "وشەی نهێنی"),
    "x.rule": ("At least 12 letters or numbers.", "اثنا عشر حرفًا أو رقمًا على الأقل.", "لانیکەم ١٢ پیت یان ژمارە."),
    "x.email.bad": ("Write a full address, such as name@example.com.", "اكتب عنوانًا كاملًا مثل name@example.com.",
                    "ناونیشانێکی تەواو بنووسە، وەک name@example.com."),
    "x.agree": ("I agree to the terms of use and to getting news about my orders by email",
                "أوافق على شروط الاستخدام وعلى تلقي أخبار طلباتي عبر البريد الإلكتروني",
                "ڕازیم بە مەرجەکانی بەکارهێنان و وەرگرتنی هەواڵی داواکارییەکانم بە ئیمەیڵ"),
    "x.sign": ("Sign in", "تسجيل الدخول", "چوونەژوورەوە"),
    "x.new": ("No account yet?", "ليس لديك حساب؟", "هێشتا هەژمارت نییە؟"),
    "x.forgot": ("I forgot my password", "نسيت كلمة المرور", "وشەی نهێنیم لەبیر کردووە"),
    "x.found": ("3 found", "عدد النتائج 3", "3 دۆزرایەوە"),
    "x.lost": ("This cannot be undone.", "لا يمكن التراجع عن هذا الإجراء.", "ئەمە ناگەڕێتەوە."),
    "x.word": ("lamp", "مصباح", "چرا"),
}
SAMPLE = {  # props that show each component; a state or a variant is added to them
    "button": {"label": "@x.add"},
    "icon-button": {"label": "@x.edit", "icon": "box"},
    "field": {"label": "@x.email", "hint": "@x.email.bad", "type": "email", "value": "name@example.com", "optional": True},
    "select": {"label": "@x.name", "value": "a", "options": [{"value": "a", "label": "@x.price"}, {"value": "b", "label": "@x.stock"}]},
    "checkbox": {"label": "@x.agree"},
    "switch": {"label": "@x.agree", "hint": "@x.note"},
    "search-field": {"value": "@x.word", "result": "@x.found"},
    "table": {"caption": "@x.title", "select": True, "rows": "$rows", "columns": [
        {"key": "name", "label": "@x.name", "sort": "ascending", "main": True}, {"key": "code", "label": "@x.code", "kind": "code"},
        {"key": "stock", "label": "@x.stock"},
        {"key": "price", "label": "@x.price", "kind": "number", "sort": True}]},
    "card": {"title": "@x.title", "over": "@x.stock", "text": "@x.agree", "value": 125000, "valueLabel": "@x.price", "go": "list:default"},
    "pagination": {"page": 5, "pages": 12},
    "tabs": {"selected": "b", "tabs": [
        {"id": "a", "label": "@x.price", "panel": "<p>1</p>"}, {"id": "b", "label": "@x.agree", "count": 12, "panel": "<p>2</p>"},
        {"id": "c", "label": "@x.stock", "disabled": True}, {"id": "d", "label": "@x.note", "panel": "<p>4</p>"}]},
    "menu": {"label": "@x.edit", "align": "start", "items": [
        {"label": "@x.edit", "icon": "box", "go": "form:default"}, {"label": "@x.send", "disabled": True, "why": "@x.lost"},
        {"label": "@x.delete", "apart": True, "go": "list:default"}]},
    "badge": {"label": "@x.stock", "count": 120},
    "alert": {"title": "@x.title", "text": "@x.agree", "close": True, "actions": '<uix-c name="button" label="@x.edit" variant="quiet"></uix-c>'},
    "toast": {"text": "@x.note", "action": "@x.edit", "go": "list:default", "inline": True, "state": "open"},
    "dialog": {"title": "@x.delete", "text": "@x.lost", "confirm": "@x.delete", "inline": True, "state": "open"},
    "sheet": {"title": "@x.title", "inline": True, "state": "open"},
    "state-box": {"action": "@x.add", "go": "form:default", "icon": "box", "level": 3},
    "app-header": {"title": "@x.title", "back": "list:default", "end": '<uix-c name="icon-button" icon="search" label="@x.name"></uix-c>'},
    "nav-menu": {"current": "b", "items": [
        {"id": "a", "label": "@x.title", "icon": "box", "count": 120, "go": "list:default"},
        {"id": "g", "label": "@x.stock", "icon": "check", "items": [{"id": "b", "label": "@x.price", "icon": "info", "go": "form:default"}]},
        {"id": "c", "label": "@x.agree", "icon": "search", "disabled": True}]},
}


def text(*parts):
    with open(os.path.join(STARTERS, *parts), encoding="utf-8") as fh:
        return fh.read()


def write(*parts, body):
    path = os.path.join(*parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h.uixlib.write_text(path, body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2) + "\n")


def tag(name, props, number):
    """One <uix-c> with its props as JSON. Each sample needs its own ids."""
    given = dict(props, id="x-%s-%d" % (name, number))
    return "<uix-c name=\"%s\" props='%s'></uix-c>" % (name, html.escape(json.dumps(given, ensure_ascii=False), quote=True))


def parts_page():
    """Every component in every state and every variant."""
    out, number = [], 0
    for name in COMPONENTS:
        meta, shown = json.loads(text("components", name, "meta.json")), []
        looks = [{"variant": v} for v in meta["variants"] or [None]] + [{"state": s} for s in meta["states"][1:]]
        if name in ("card", "field"):
            looks += [{"state": s, "variant": meta["variants"][1]} for s in meta["states"][1:]]
        if name in ("menu", "nav-menu"):
            looks = [look for look in looks if look != {"variant": None}] + [{}]
        for look in looks:
            number += 1
            props = dict(SAMPLE[name], **{k: v for k, v in look.items() if v})
            if name == "app-header" and number % 2:
                props["heading"] = False
            shown.append('<div class="p-parts-one">%s</div>' % tag(name, props, number))
        out.append('<section class="p-parts-set"><h2 data-fixed class="p-parts-name">%s</h2>\n%s\n</section>' % (name, "\n".join(shown)))
    live = [
        '<uix-c name="button" label="@x.delete" act="c-dialog-open" controls="x-live-dialog" popup="dialog"></uix-c>',
        '<uix-c name="button" label="@x.edit" act="c-sheet-open" controls="x-live-sheet" popup="dialog"></uix-c>',
        '<uix-c name="button" label="@x.send" act="c-toast-show" controls="x-live-toast"></uix-c>',
        '<uix-c name="dialog" id="x-live-dialog" title="@x.delete" text="@x.lost" confirm="@x.delete" variant="danger"></uix-c>',
        '<uix-c name="sheet" id="x-live-sheet" title="@x.edit"><uix-c name="field" id="x-live-field" label="@x.name"></uix-c></uix-c>',
        '<uix-c name="toast" id="x-live-toast" text="@x.note" variant="success"></uix-c>']
    return '<main class="p-parts" id="main"><h1>{{t:x.title}}</h1>\n<div class="p-parts-live">%s</div>\n%s\n</main>\n' % ("\n".join(live), "\n".join(out))


PARTS_CSS = """.p-parts{padding:var(--space-4)}
.p-parts-live{display:flex;flex-wrap:wrap;gap:var(--space-2)}
.p-parts-set{padding-block:var(--space-6)}
.p-parts-name{font-size:var(--type-size-md)}
.p-parts-one{padding-block:var(--space-2)}
"""
NOT_HERE = "This test page has no such state."


def screen(name, page, states, roles=("admin", "viewer")):
    return {"id": name, "label": name, "page": "app/" + page, "states": [{"id": s, "label": s} for s in states],
            "notApplicable": {s: NOT_HERE for s in ("loading", "empty", "error") if s not in states}, "roles": list(roles)}


def make_project(folder):
    """The demo project with all 23 starters, their texts in three languages and one board that shows them."""
    h.make_demo(folder)
    design = os.path.join(folder, "design")
    for old in ("components", "templates", "pages/app", "boards/app"):
        shutil.rmtree(os.path.join(design, old))
    for kind in ("components", "templates"):
        shutil.copytree(os.path.join(STARTERS, kind), os.path.join(design, kind))
    write(design, "brand", "icons", "sprite.svg", body='<svg xmlns="http://www.w3.org/2000/svg">%s</svg>\n' % "".join(
        '<symbol id="%s" viewBox="0 0 24 24"><path d="%s" fill="none" stroke="currentColor" stroke-width="2"/></symbol>' % one
        for one in ICONS.items()))
    rows = [("Desk lamp", "مصباح مكتب", "چرای مێز", 25000), ("Bookshelf", "رف كتب", "ڕەفەی کتێب", 180000), ("Chair", "كرسي", "کورسی", 95000)]
    for at, lang in enumerate(("en", "ar", "ckb")):
        write(design, "data", "strings.%s.json" % lang, body={key: value[at] for key, value in TEXTS.items()})
        normal = [{"name": row[at], "code": "KX-%d-A" % (1041 + place), "stock": str(place + 3), "price": row[3]} for place, row in enumerate(rows)]
        edit = '<uix-c name="button" label="@x.edit" variant="quiet" go="form:default"></uix-c>'
        normal = [dict(row, actions=edit) for row in normal]
        write(design, "data", "fixtures", "stress.%s.json" % lang, body={
            "normal": {"rows": normal}, "long": {"rows": [dict(row, name=" ".join([row["name"]] * 14)) for row in normal]},
            "big": {"rows": [dict(row, price=10000000000) for row in normal]}, "empty": {"rows": []}, "one": {"rows": normal[:1]},
            "many": {"rows": {"$repeat": 60, "item": dict(normal[0], name=normal[0]["name"] + " {i}")}}})

    def page(name, **more):
        write(design, "pages", "app", name, "page.json", body=dict({
            "v": 1, "id": "app/" + name, "level": "parts", "template": None, "props": {}, "parts": {}, "css": None, "js": None}, **more))
    page("parts", level="full", html="page.html", css="page.css")
    write(design, "pages", "app", "parts", "page.html", body=parts_page())
    write(design, "pages", "app", "parts", "page.css", body=PARTS_CSS)
    columns = SAMPLE["table"]["columns"]
    page("list", template="list-page", parts={"tools": "parts/tools.html", "bulk": "parts/bulk.html"}, props={
        "title": "@x.title", "note": "@x.note", "rows": "$rows", "columns": columns, "select": True, "search": "@x.name",
        "result": "@x.found", "create": "@x.add", "createGo": "form:default", "editors": ["admin"], "page": 2, "pages": 9,
        "filters": [dict(SAMPLE["select"], id="x-filter")], "sort": dict(SAMPLE["select"], id="x-sort", label="@x.price")})
    write(design, "pages", "app", "list", "parts", "tools.html", body='<uix-c name="icon-button" icon="more" label="@x.send"></uix-c>\n')
    write(design, "pages", "app", "list", "parts", "bulk.html", body='<uix-c name="button" label="@x.delete" variant="danger"></uix-c>\n')
    card = {"title": "name", "over": "code", "text": "stock", "value": "price"}
    page("cards", template="list-page", props={"title": "@x.title", "rows": "$rows", "columns": columns, "view": "cards", "card": card})
    page("both", template="list-page", props={"title": "@x.title", "rows": "$rows", "columns": columns, "card": card,
                                              "sort": dict(SAMPLE["select"], id="x-sort", label="@x.price")})
    page("form", template="form-page", props={
        "title": "@x.edit", "note": "@x.note", "mode": "update", "cancelGo": "list:default", "saveAct": None, "editors": ["admin"],
        "draft": "@x.note", "sections": [
            {"title": "@x.title", "note": "@x.rule", "fields": [
                {"name": "name", "label": "@x.name", "value": "$rows.0.name", "required": True},
                {"name": "code", "label": "@x.code", "value": "$rows.0.code", "hint": "@x.rule", "optional": True},
                {"name": "email", "label": "@x.email", "type": "email", "value": "name", "error": "@x.email.bad", "optional": True},
                {"as": "select", "name": "kind", "label": "@x.price", "options": SAMPLE["select"]["options"], "error": "@x.lost"}]},
            {"title": "@x.stock", "fields": [
                {"name": "note", "variant": "area", "label": "@x.note", "optional": True},
                {"as": "checkbox", "name": "agree", "label": "@x.agree"}, {"as": "switch", "name": "live", "label": "@x.stock"}]}]})
    page("auth", template="auth-page", props={
        "title": "@x.sign", "text": "@x.note", "submit": "@x.sign", "submitGo": "list:default",
        "fields": [{"name": "email", "label": "@x.email", "type": "email", "autocomplete": "username", "required": True},
                   {"name": "password", "label": "@x.password", "type": "password", "hint": "@x.rule",
                    "autocomplete": "current-password", "error": "@x.email.bad", "required": True},
                   {"as": "checkbox", "name": "stay", "label": "@x.agree"}],
        "other": {"text": "@x.new", "label": "@x.add", "go": "form:default"}, "back": {"label": "@x.forgot", "go": "auth:sent"},
        "words": {"locked": {"text": "@x.lost", "action": "@x.forgot", "go": "auth:sent"}}},
        parts={"tools": "parts/tools.html"})
    write(design, "pages", "app", "auth", "parts", "tools.html", body='<uix-c name="button" label="@x.send" variant="quiet"></uix-c>\n')
    system = os.path.join(design, "boards", "shared", "02-design-system", "board.json")
    h.uixlib.write_json(system, dict(h.uixlib.read_json(system), components=COMPONENTS))
    write(design, "boards", "app", "10-sample", "board.json", body={
        "v": 1, "id": "app/10-sample", "step": 10, "title": "Starters",
        "profile": {"part": [], "job": [], "stakes": [], "shape": [], "volume": []},
        "screens": [
            screen("parts", "parts", ["default"]),
            screen("list", "list", ["default", "loading", "empty", "first", "none", "error", "denied", "offline"]),
            screen("cards", "cards", ["default", "loading", "empty", "error"]),
            screen("both", "both", ["default", "loading", "empty", "error"]),
            screen("form", "form", ["default", "loading", "error", "saving", "saved", "failed", "readonly", "denied"]),
            screen("auth", "auth", ["default", "loading", "error", "locked", "expired", "sent"], ["viewer"])],
        "data": ["normal", "long", "big", "empty", "one", "many"], "axes": [], "components": COMPONENTS, "rules": [], "motion": [],
        "elements": [], "summary": ["Every starter in every state."], "log": [], "seen": None})
    return design


class Shipped(unittest.TestCase):
    now = ""

    def _formatMessage(self, msg, standardMsg):
        return "%s: %s" % (self.now, super()._formatMessage(msg, standardMsg[:600]))

    def each(self, kinds=("components", "templates")):
        for kind in kinds:
            file = "component" if kind == "components" else "template"
            for name in COMPONENTS if kind == "components" else TEMPLATES:
                self.now = name
                meta = json.loads(text(kind, name, "meta.json")) if kind == "components" else {}
                yield name, text(kind, name, file + ".js"), text(kind, name, file + ".css"), meta

    def components(self):
        return self.each(("components",))

    def test_folders_and_files(self):
        self.assertEqual(sorted(os.listdir(STARTERS)), ["components", "templates"])
        for kind, names, files in (("components", COMPONENTS, ["component.css", "component.js", "meta.json"]),
                                   ("templates", TEMPLATES, ["template.css", "template.js"])):
            self.assertEqual(sorted(os.listdir(os.path.join(STARTERS, kind))), sorted(names))
            for name in names:
                self.assertEqual(sorted(os.listdir(os.path.join(STARTERS, kind, name))), files, name)

    def test_one_registration_and_a_props_line(self):
        for name, js, _, _ in self.each():
            kind = "component" if name in COMPONENTS else "template"
            self.assertEqual(re.findall(r"UIX\.(component|template|page|rule)\('([^']+)'", js), [(kind, name)])
            self.assertRegex(js.split("\n")[0], r"^/\* props: .+; uses: .+ \*/$")
            uses = js.split("\n")[0].rsplit("uses: ", 1)[1][:-3]
            called = set(re.findall(r"ctx\.c\('([^']+)'", js))
            self.assertEqual(sorted(called), [] if uses == "-" else uses.split(", "))
            for action in re.findall(r"UIX\.action\('([^']+)'", js):
                self.assertTrue(action.startswith("%s-%s-" % (kind[0], name)), action)

    def test_class_prefix(self):
        for name, js, css, _ in self.each():
            own = "%s-%s" % ("c" if name in COMPONENTS else "t", name)
            for one in re.findall(r"\.([a-zA-Z][\w-]*)", re.sub(r"\{[^{}]*\}", "{}", css)):
                self.assertTrue(one == own or one.startswith(own + "-") or one.startswith("is-") or one == "b-ic", one)
            for one in re.findall(r"@keyframes ([\w-]+)", css):
                self.assertTrue(one.startswith(own + "-"), one)

    def test_size_guide(self):
        for _, js, css, _ in self.each():
            self.assertLess(js.count("\n"), 70)
            self.assertLess(css.count("\n"), 45)

    def test_no_look_of_its_own(self):
        for name, js, css, _ in self.each():
            for source in (js, css):
                self.assertIsNone(re.search(r"(?<![&\w])#[0-9a-fA-F]{3,8}\b(?!-)|\b(rgb|hsl|oklch)a?\(|box-shadow|gradient|font-family|text-transform|\u2014", source))
            for value in re.findall(r"border(?:-[a-z]+)*-radius:([^;}]+)", css):
                self.assertRegex(value, r"^(var\(--radius-\w+\)|0|inherit)$")
            self.assertNotRegex(js, r"<path|<svg|style=")

    def test_numbers_are_tokens(self):
        for _, _, css, _ in self.each():
            plain = re.sub(r"@media[^{]+|var\(--[\w-]+\)", "", css)
            self.assertEqual(re.findall(r"\b[1-9]\d*(?:\.\d+)?(?:px|rem|em|pt|ms|s|ch|vw|vh)\b", plain), [])

    def test_logical_directions_only(self):
        for _, _, css, _ in self.each():
            self.assertIsNone(re.search(r"(?<![\w-])(left|right|(margin|padding|border)-(left|right|top|bottom)|width|height|top|bottom)\s*:", re.sub(r"@media[^{]+", "", css)))
            self.assertNotRegex(css, r":\s*(left|right)\b")

    def test_states(self):
        for name, js, css, meta in self.components():
            states = meta["states"]
            self.assertEqual(states[0], "default")
            if name in INTERACTIVE and name not in ("dialog", "sheet"):
                need = set(FORCED)
                if name in ("field", "search-field"):
                    need.discard("pressed")  # a text box has no pressed look
                self.assertLessEqual(need, set(states))
            if name in FIELDS:
                self.assertIn("error", states)
            if name in ("field", "select"):
                self.assertLessEqual({"filled", "readonly"}, set(states))
            if name in WAITS:
                self.assertIn("loading", states)
            for state in states[1:]:
                hook = PSEUDO.get(state, "\0") in css + js or ".is-" + state in css or "'%s'" % state in js and "props.state === '%s'" % state in js
                self.assertTrue(hook, state)
                self.assertRegex(js, r"props\.state[\s\S]*'%s'|'%s'[\s\S]*props\.state" % (state, state))

    def test_accessibility_contract(self):
        pages = h.uixlib.read_json(os.path.join(h.PLUGIN, "data", "sources.json"))["pages"]
        for name, js, css, meta in self.components():
            a11y = meta["a11y"]
            for key in ("role", "name", "focus", "announces", "touch", "reduced"):
                self.assertTrue(a11y[key].strip(), key)
            for key in a11y["keys"]:
                self.assertEqual(sorted(key), ["does", "key"])
            if "source" in a11y:
                self.assertIn(a11y["source"], pages)
            if name in INTERACTIVE:
                self.assertIn(":focus-visible", css)
                self.assertTrue(a11y["keys"])
            if name in ("dialog", "sheet", "menu"):
                self.assertRegex(a11y["focus"], r"goes to .*returns to the button")
            if name in ("toast", "alert", "state-box"):
                self.assertRegex(js, r"'alert' : 'status'")
            if name in FIELDS:
                self.assertIn("aria-describedby", js)
                self.assertIn("ctx.icon('error')", js)
            if name in INTERACTIVE and re.search(r"<(button|input|select|textarea|a) ", js) and name not in ("card",):
                self.assertIn("var(--size-touch-min)", css)

    def test_directions(self):
        for _, _, css, meta in self.components():
            for one in meta["dir"]["mirrors"]:
                self.assertRegex(css, r'\[dir="rtl"\] [^{}]*\.%s\b[^{}]*\{' % re.escape(one))

    def test_motion_guards(self):
        for _, js, css, _ in self.each():
            inside = "".join(re.findall(r"@media \(prefers-reduced-motion:no-preference\)\{\n([\s\S]*?)\n\}", css))
            for line in css.split("\n"):
                if re.search(r"\b(transition|animation):", line):
                    self.assertIn(line, inside)
                    for selector in line.split("{")[0].split(","):
                        self.assertTrue(selector.startswith(':root:not([data-motion="reduce"]) '), selector)
                    self.assertRegex(line, r"var\(--motion-duration-\w+\)")
            self.assertNotRegex(js, r"\.animate\(|requestAnimationFrame|behavior:\s*'smooth'")

    def test_texts(self):
        for name, js, _, meta in self.each():
            keys = set(re.findall(r"ctx\.t\('([^']+)'", js))
            own = ("c.%s." if name in COMPONENTS else "t.%s.") % name
            for key in keys:
                self.assertTrue(key.startswith(own), key)
                self.assertIn(key, TEXTS)
            if meta:
                self.assertEqual(sorted(keys), sorted(meta["strings"]))
            code = re.sub(r"/\*[\s\S]*?\*/", "", js)
            shown = re.findall(r">([^<>${}'`+&]*[A-Za-z]{3,}[^<>${}'`+&]*)<", code)
            self.assertEqual(shown, [], "words written in the script")

    def test_samples_fit_a_project_in_any_language(self):
        """A sample may use the texts of its own starter, or letters, codes and numbers. Other words exist in no other project."""
        for _, js, _, meta in self.components():
            known = set(re.match(r"/\* props: (.*?); (?:uses|sends)", js).group(1).replace(",", " ").split())
            self.assertLessEqual(set(meta.get("sample", {})), known)
            for value in re.findall(r': "([^"]*)"', json.dumps(meta.get("sample", {}))):
                if value.startswith("@"):
                    self.assertIn(value[1:], meta["strings"])
                else:
                    self.assertNotRegex(value, r"\s[a-z]|[a-z]\s|\$", value)

    def test_native_names_are_not_claimed(self):
        for name, _, _, meta in self.components():
            self.assertEqual((meta["v"], meta["name"], meta["rules"]), (1, name, []))
            self.assertNotIn("starter", meta)
            self.assertIn("web", meta["native"])
            for platform, one in meta["native"].items():
                self.assertIn(platform, ("web", "swiftui", "compose", "flutter", "react-native"))
                self.assertIsNone(one["checked"])
                self.assertIsNone(one["ref"])


# Presses the sort button of the table script on a small stand-in for the page, and prints the order after each press.
SORT = r"""
var fs = require('fs'), vm = require('vm'), given = JSON.parse(fs.readFileSync(0, 'utf8')), acts = {};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), { UIX: { component: function () {}, action: function (name, fn) { acts[name] = fn; } },
  document: { addEventListener: function () {} } });
var way = 'none', line = { dataset: { sorted: '{name}' } }, rows = given.values.map(function (value) {
  return { children: [{ dataset: { value: value }, classList: { contains: function (name) { return given.number && name === 'c-table-number'; } } }] }; });
var head = { getAttribute: function () { return way; }, setAttribute: function (name, value) { way = value; } };
head.parentElement = { children: [head] };
var body = { rows: rows, append: function (row) { rows.splice(rows.indexOf(row), 1); rows.push(row); } };
var table = { tBodies: [body], querySelectorAll: function () { return [head]; }, parentElement: { querySelector: function () { return line; } } };
var press = function () {
  acts['c-table-sort']({ textContent: 'x', closest: function (name) { return name === 'th' ? head : table; } }, { lang: given.lang });
  return rows.map(function (row) { return row.children[0].dataset.value; }); };
console.log(JSON.stringify([press(), press()]));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed, so the script of the table cannot run here")
class TableSort(unittest.TestCase):
    def order(self, values, number=True, lang="en"):
        path = os.path.join(STARTERS, "components", "table", "component.js")
        done = subprocess.run([shutil.which("node"), "-e", SORT, path], input=json.dumps({"values": values, "number": number, "lang": lang}),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def both_ways(self, right, **more):
        mixed = right[1::2] + right[::2]
        self.assertEqual(self.order(mixed, **more), [right, right[::-1]])

    def test_minus_and_fractions(self):
        self.both_ways(["-10", "-5", "1.25", "1.5", "3", "12"])

    def test_grouping_marks(self):
        self.both_ways(["\u22122,000", "950", "1,200", "10 000", "1,000,000.5"])

    def test_digits_of_other_scripts(self):
        self.both_ways(["-\u0661\u0660", "\u0661\u066b\u0665", "2", "\u0661\u0662", "\u06f1\u06f5", "\u0661\u066c\u0662\u0660\u0660"], lang="ar")

    def test_signs_beside_the_number(self):
        self.both_ways(["-$20", "$3", "4%", "15 kg"])

    def test_an_empty_cell_stays_last(self):
        self.assertEqual(self.order(["", "7", "-1"]), [["-1", "7", ""], ["7", "-1", ""]])

    def test_words_keep_the_order_of_the_language(self):
        self.both_ways(["\u00e9clair", "Item 2", "Item 10", "zebra"], number=False)


# Draws one starter with every other starter it uses, outside a browser. {{t:key}} and ctx.t give the key back.
DRAW = r"""
var fs = require('fs'), vm = require('vm'), path = require('path'), given = JSON.parse(fs.readFileSync(0, 'utf8')), made = {}, root = process.argv[1];
var esc = function (v) { return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); };
var Safe = function (text) { this.text = text; }; Safe.prototype.toString = function () { return this.text; };
var UIX = { action: function () {}, raw: function (v) { return new Safe(String(v)); },
  component: function (name, fn) { made[name] = fn; }, template: function (name, fn) { made['t-' + name] = fn; },
  html: function (parts) { var out = parts[0]; for (var i = 1; i < parts.length; i += 1) { var v = arguments[i]; out += (v instanceof Safe ? v.text : v === undefined || v === null || v === false ? '' : esc(v)) + parts[i]; } return new Safe(out); } };
var none = function () {}, Watch = function () { this.observe = none; };
var box = vm.createContext({ UIX: UIX, MutationObserver: Watch, addEventListener: none, document: { addEventListener: none, documentElement: {} } });
['components', 'templates'].forEach(function (kind) { fs.readdirSync(path.join(root, kind)).forEach(function (name) {
  vm.runInContext(fs.readFileSync(path.join(root, kind, name, kind.slice(0, -1) + '.js'), 'utf8'), box); }); });
var ctx = { lang: 'en', dir: 'ltr', role: given.role || 'admin', state: given.state || 'default', screen: 's', t: function (key) { return key; }, n: String,
  d: function (key) { return key; }, is: function (state) { return state === ctx.state; }, icon: function (name) { return new Safe('<svg data-icon="' + name + '"></svg>'); },
  c: function (name, props) { return new Safe(String(made[name](props, ctx))); } };
console.log(String(made[given.name](given.name.indexOf('t-') ? given.props : { props: given.props }, ctx)));
"""


def rule(css, selector):
    """The declarations of every rule with exactly this selector."""
    return re.findall(r"(?m)^%s\{([^}]*)\}" % re.escape(selector), css)


@unittest.skipUnless(shutil.which("node"), "node is not installed, so the starters cannot be drawn here")
class Drawn(unittest.TestCase):
    ROWS = [{"name": "Lamp", "code": "KX-1041-A", "stock": "3", "price": 25, "actions": "<i>edit</i>"}]
    COLUMNS = [{"key": "name", "label": "Name", "main": True, "sort": True}, {"key": "code", "label": "Code", "kind": "code"},
               {"key": "stock", "label": "In stock"}, {"key": "price", "label": "Price", "kind": "number"}]
    CARD = {"title": "name", "over": "code", "text": "stock", "value": "price"}

    def draw(self, name, props, **more):
        done = subprocess.run([shutil.which("node"), "-e", DRAW, STARTERS], input=json.dumps(dict(more, name=name, props=props)),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def words(self, markup):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", markup))

    def test_every_sample_draws_something(self):
        """The design system board draws each part from its own sample."""
        seen = {"menu": r'role="menuitem"', "nav-menu": r'aria-current="page"', "table": r'role="rowheader"', "tabs": r'role="tab"', "select": r"<option[^>]* selected",
                "pagination": r'aria-current="page"', "toast": r"KX-1041", "icon-button": r"data-icon", "badge": r">3<", "app-header": r"data-go", "dialog": r"OK"}
        for name in COMPONENTS:
            meta = json.loads(text("components", name, "meta.json"))
            props = dict({"id": "s", "label": "Sample", "title": "Sample"}, **meta.get("sample", {}))
            for variant in meta["variants"] or [None]:
                out = self.draw(name, dict(props, variant=variant))
                self.assertTrue(self.words(out).strip() or "<svg" in out, "%s %s" % (name, variant))
                if name != "badge" or variant == "count":
                    self.assertRegex(out, seen.get(name, "<"), "%s %s" % (name, variant))

    def test_no_second_banner(self):
        for name, props in (("dialog", {"title": "Leave?", "text": "Sure?", "confirm": "Leave"}), ("sheet", {"title": "News", "end": "<i>x</i>"})):
            for state in ("default", "open"):
                self.assertNotRegex(self.draw(name, dict(props, state=state)), r"<(header|footer)\b", name)

    def test_toast_keeps_its_button_whole(self):
        out, css = self.draw("toast", {"text": "Saved", "action": "Undo", "state": "open"}), text("components", "toast", "component.css")
        self.assertRegex(out, r'<div class="c-toast-action"><button[^>]*>(?:(?!</div>).)*Undo')
        self.assertNotIn("c-toast-action", self.draw("toast", {"text": "Saved", "state": "open"}))
        self.assertIn("flex:none", rule(css, ".c-toast-action")[0])
        phone = css.split("@media (max-width:639px){")[1].split("\n}")[0]
        self.assertRegex(phone, r"\.c-toast-action\{[^}]*grid-row:2")

    def test_card_says_what_a_fact_is(self):
        card = {"title": "Lamp", "text": "28 Dec", "value": 40}
        self.assertIn("Back on: 28 DecDeposit: 40", self.words(self.draw("card", dict(card, textLabel="Back on", valueLabel="Deposit"))))
        self.assertNotIn(":", self.words(self.draw("card", card)))

    def test_list_takes_the_names_of_the_facts_from_the_columns(self):
        out = self.words(self.draw("t-list-page", {"title": "Goods", "rows": self.ROWS, "columns": self.COLUMNS, "card": self.CARD, "view": "cards"}))
        for fact in ("Code: KX-1041-A", "In stock: 3", "Price: 25"):
            self.assertIn(fact, out)

    def test_list_changes_with_the_width(self):
        props = {"title": "Goods", "rows": self.ROWS, "columns": self.COLUMNS, "card": self.CARD, "sort": {"label": "Sort", "options": ["a"]}}
        for state in ("default", "loading"):
            out = self.draw("t-list-page", props, state=state)
            wide, narrow = out.split('<div class="t-list-page-wide">')[1].split('<div class="t-list-page-narrow">')
            self.assertTrue("<table" in wide and "c-card" not in wide and "c-card" in narrow and "<table" not in narrow, state)
            self.assertIn('t-list-page-filter t-list-page-narrow"', out)
        for view, table, cards in (("table", True, False), ("cards", False, True)):
            out = self.draw("t-list-page", dict(props, view=view))
            self.assertEqual(("<table" in out, "c-card" in out, "t-list-page-narrow" in out), (table, cards, False), view)
        self.assertNotIn("c-card", self.draw("t-list-page", {"title": "Goods", "rows": self.ROWS, "columns": self.COLUMNS}))
        css = text("templates", "list-page", "template.css")
        base, wide = css.split("@media (min-width:640px){")
        self.assertIn(".t-list-page-wide{display:none}", base)
        self.assertNotIn("t-list-page-narrow", base)
        self.assertIn(".t-list-page-wide{display:block}", wide)
        self.assertIn(".t-list-page-narrow{display:none}", wide)

    def test_sort_box_stays_when_no_column_sorts(self):
        plain = [dict(one, sort=None) for one in self.COLUMNS]
        out = self.draw("t-list-page", {"title": "Goods", "rows": self.ROWS, "columns": plain, "card": self.CARD, "sort": {"label": "Sort", "options": ["a"]}})
        self.assertIn('class="t-list-page-filter"', out)

    def test_table_keeps_codes_whole_and_actions_in_sight(self):
        out = self.draw("table", {"caption": "Goods", "columns": self.COLUMNS, "rows": self.ROWS, "variant": "scroll"})
        self.assertEqual(re.findall(r'c-table-code"[^>]*data-value="([^"]*)"', out), ["KX-1041-A"])
        css = text("components", "table", "component.css")
        self.assertIn("white-space:nowrap", rule(css, ".c-table-code bdi")[0])
        actions = rule(css, ".c-table-scroll .c-table-actions")[0]
        self.assertIn("position:sticky", actions)
        self.assertIn("inset-inline-end:0", actions)
        self.assertIn("background-color:inherit", actions)
        self.assertIn("background-color:var(--bg-page)", rule(css, ".c-table-scroll .c-table-row")[0])

    def test_read_only_form_has_no_help_for_writing(self):
        fields = [{"name": "code", "label": "Code", "value": "T-014", "hint": "Three numbers", "optional": True},
                  {"as": "select", "name": "kind", "label": "Kind", "options": ["a"], "value": "a", "hint": "Choose one", "optional": True}]
        props = {"title": "Change", "sections": [{"title": "Part", "note": "About it", "fields": fields}], "editors": ["admin"]}
        for more in ({"state": "readonly"}, {"role": "viewer"}):
            out = self.draw("t-form-page", props, **more)
            for gone in ("Three numbers", "Choose one", "optional", "aria-describedby"):
                self.assertNotIn(gone, out)
            self.assertTrue("T-014" in out and "About it" in out)
        out = self.draw("t-form-page", props)
        self.assertTrue("Three numbers" in out and "Choose one" in out and "c.field.optional" in out)

    def test_read_only_answer_stands_under_its_label(self):
        self.assertIn("text-align:match-parent", rule(text("components", "field", "component.css"), ".c-field-box.is-readonly")[0])


class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="uixmap-starters-")
        cls.design = make_project(cls.folder)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def test_checks_and_build(self):
        code, out, err = h.run("check", "--project", self.folder, "--json")
        found = json.loads(out)
        errors = ["%s %s:%s %s" % (f["check"], f["path"], f["line"], f["message"]) for f in found["findings"] if f["level"] == "error"]
        self.assertEqual(errors, [], err)
        self.assertEqual(code, 0)
        code, out, err = h.run("build", "--all", "--project", self.folder)
        self.assertEqual(code, 0, out + err)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--make"]:
        print(make_project(sys.argv[2]))
    else:
        unittest.main()
