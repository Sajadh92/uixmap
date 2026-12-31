#!/usr/bin/env python3
"""Projects of very different shapes, to prove that the layout of the boards is a rule and not a fit for one example.

    python3 tools/tests/browser/shapes.py FOLDER [name ...]
    node tools/tests/browser/layout.js FOLDER

Each shape is a real project, made by scaffold.py and built by build.py. Only its data differ. Standard library only.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import p1_helpers as h

ALL = ["phone-ios", "phone-android", "tablet", "laptop", "tv"]
WORDS = ["Orders", "Stock", "Reports", "Customers", "Refunds", "Suppliers", "Invoices", "Staff", "Settings", "Branches"]
ARABIC = ["الطلبات", "المخزون", "التقارير", "الزبائن", "المرتجعات", "الموردون", "الفواتير", "الموظفون", "الإعدادات", "الفروع"]
STATES = ["Default", "Loading", "Empty", "Error", "No permission", "Offline", "Saving", "Saved", "Conflict with another person", "Expired", "Locked", "Partly loaded", "Search without a result", "Archived"]


def ids(prefix, labels):
    return [{"id": "%s%d" % (prefix, at) if at else "default", "label": label} for at, label in enumerate(labels)]


def axis(name, *values):
    slug = name.lower().replace(" ", "-")
    return {"id": slug, "label": name, "values": [{"id": "v%d" % at, "label": label} for at, label in enumerate(values)]}


# boards: how many. titles: a function of the place. steps: the labels of the screens. states: for each screen, the labels.
SHAPES = {
    "one-of-all": {"langs": "en", "themes": "light", "devices": ["phone-ios"], "roles": 1, "name": "A", "boards": 1, "title": lambda n: ("X", "س"),
                   "steps": ["Home"], "states": [["Default"]], "data": [], "axes": []},
    "arabic-only": {"langs": "ar", "themes": "dark", "devices": ["phone-android"], "roles": 1, "name": "سوق", "boards": 3, "title": lambda n: ("س", "س"),
                    "steps": ["الرئيسية", "التفاصيل"], "states": [["عادية", "تحميل"], ["عادية"]], "data": [], "axes": []},
    "very-large": {"langs": "en,ar,ckb,tr,fa,fr,de", "themes": "light,dark,dim", "devices": ALL, "roles": 6, "name": "Group of hospitals, clinics and pharmacies of the whole country", "boards": 90,
                   "title": lambda n: (WORDS[n % 10] + " of branch %d" % n, ARABIC[n % 10] + " للفرع %d" % n),
                   "steps": ["%d. %s" % (n + 1, WORDS[n % 10]) for n in range(12)], "states": [STATES] * 12, "data": ["normal", "long", "big", "empty", "one", "many"],
                   "axes": [axis("Density", "Compact", "Comfortable", "Wide")]},
    "long-names": {"langs": "en,ar", "themes": "light,dark", "devices": ALL[:4], "roles": 2, "name": "Donaudampfschifffahrtsgesellschaft", "boards": 6,
                   "title": lambda n: (("Rechtsschutzversicherungsgesellschaftenverzeichnis", "Everything that a night nurse must hand over to the next one before leaving the ward for the weekend", "Go")[n % 3],
                                       ("استعراض كل ما يجب أن تسلمه ممرضة الليل إلى الممرضة التالية قبل أن تترك الردهة", "قائمة", "تسليم")[n % 3]),
                   "steps": ["Kraftfahrzeughaftpflichtversicherung", "Look at the whole list and choose one"], "states": [STATES[:4], STATES[6:12]], "data": ["normal", "long"], "axes": []},
    "strange-groups": {"langs": "en,ar", "themes": "light,dark", "devices": ALL[:3], "roles": 3, "name": "Kiosk", "boards": 4, "title": lambda n: (WORDS[n], ARABIC[n]),
                       "steps": WORDS[:4], "states": [STATES[:5]] * 4, "data": ["normal", "many"],
                       "axes": [axis("Season", "Summer", "Winter"), axis("Currency", "IQD", "USD", "EUR"), axis("Plan", "Free", "Paid"), axis("API", "Ideal", "Today"),
                                axis("Table", *[str(n) for n in range(1, 31)]), axis("Weather", "Sun", "Rain")]},
    "steps-differ": {"langs": "en,ar", "themes": "light,dark", "devices": ["laptop"], "roles": 4, "narrow": True, "name": "Desk", "boards": 5, "title": lambda n: (WORDS[n], ARABIC[n]),
                     "steps": ["Start", "Fill in", "Done"], "states": [["Default"], STATES, STATES[:2]], "data": ["normal"], "axes": [axis("Density", "Compact", "Comfortable")]},
    "screen-only-tv": {"langs": "en,ar,ckb", "themes": "dark", "devices": ["tv"], "roles": 1, "name": "Hall screen", "boards": 2, "title": lambda n: (WORDS[n], ARABIC[n]),
                       "steps": ["Numbers"], "states": [STATES[:3]], "data": [], "axes": []},
}


def make(root, name):
    shape, folder = SHAPES[name], os.path.join(root, name)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    code, out, err = h.run("scaffold", "init", "--project", folder, "--demo", "--langs", shape["langs"], "--themes", shape["themes"], "--brand", "#0f766e", "--id", name, "--name", shape["name"])
    if code:
        raise SystemExit(name + ": " + out + err)
    design = os.path.join(folder, "design")

    def load(path):
        with open(os.path.join(design, path), encoding="utf-8") as fh:
            return json.load(fh)

    def save(path, value):
        os.makedirs(os.path.dirname(os.path.join(design, path)), exist_ok=True)
        with open(os.path.join(design, path), "w", encoding="utf-8") as fh:
            json.dump(value, fh, ensure_ascii=False, indent=1)
    faces = load("interfaces.json")
    face = faces["interfaces"][0]
    face["devices"] = shape["devices"]
    face["roles"] = [{"id": "r%d" % n, "label": ("Admin", "Viewer", "Night nurse", "Cashier", "Pharmacist on call", "Owner")[n]} for n in range(shape["roles"])]
    save("interfaces.json", faces)
    config = load("board.config.json")
    config["project"]["barLang"] = "ar" if shape["langs"] == "ar" else "en"
    save("board.config.json", config)
    boards = load("boards.json")
    base = load("boards/app/10-sample/board.json")
    kept = [one for one in boards["boards"] if one["id"] != "app/10-sample"]
    shutil.rmtree(os.path.join(design, "boards/app/10-sample"))
    for n in range(shape["boards"]):
        en, ar = shape["title"](n)
        board = json.loads(json.dumps(base))
        roles = [one["id"] for one in face["roles"]]
        board.update(id="app/%d-b%d" % (10 + n, n), step=10 + n, title=en, titles={"ar": ar}, data=shape["data"], axes=shape["axes"], rules=board["rules"] if n % 2 else [])
        board["screens"] = [{"id": "s%d" % at, "label": label, "page": "app/sample-list", "states": ids("t", shape["states"][at]), "notApplicable": {},
                             "roles": roles[:at + 1] if shape.get("narrow") else roles} for at, label in enumerate(shape["steps"])]
        save("boards/%s/board.json" % board["id"], board)
        kept.append({"id": board["id"], "interface": "app", "kind": "screens", "title": en, "titles": {"ar": ar}, "needs": [], "status": ("proposed", "wip", "todo")[n % 3] if n else "wip", "version": 1})
    boards["boards"] = kept
    save("boards.json", boards)
    code, out, err = h.run("build", "build", "--project", folder, "--all")
    made = [one for one in os.listdir(os.path.join(design, "dist")) if one.endswith(".html")]
    print("%-15s %3d pages  %s" % (name, len(made), "" if made else (out + err)[-800:]))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for one in sys.argv[2:] or SHAPES:
        make(os.path.abspath(sys.argv[1]), one)
