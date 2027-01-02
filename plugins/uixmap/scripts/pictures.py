#!/usr/bin/env python3
"""Pictures of a built board as its owner will meet it, for the reviewer that only looks.

    pictures.py take (--board ID | --page FILE) [--only NAME,NAME] [--most N]
    pictures.py list (--board ID | --page FILE)     what would be taken, and why each one

It opens the built file in an installed Chrome, Chromium or Edge that nobody sees, with an empty profile and no network:
at the top, in the middle of a long section, with the menu and the settings open, at a width between the usual ones, on a
phone, in each language and theme of the boards; then every state of every screen of the product, small screens beside
each other on one sheet. Then it walks through the widths, 40 px at a time, the page itself and each screen of the product
in the range of its devices: it measures every width, and draws the page just before and just after each width where the
layout changes. For a board it also runs "Check all" and saves that report. Everything goes to
reviews/<board stem>/seen/<first 12 of the build>.*, where the reviewers and gates.py look.

Every command takes --project DIR and --json. Another browser: --browser FILE, or UIXMAP_BROWSER. Exit codes: 0 ok,
1 taken, but something could not be (it is named), 2 bad input or no browser. Python 3.9 standard library only.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uixlib

MOST, ART_MOST = 30, 12         # pictures of one board, and more when its look carries an idea; a picture costs the reviewer about as much as a page of text
WAIT, CHECK_WAIT = 20, 240      # seconds: for one answer of the browser, and for "Check all"
WIDE, BETWEEN, SMALL, PHONE = (1440, 1000), (750, 1000), (1100, 760), (390, 844)
NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome")
PLACES = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
          "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/opt/pw-browsers/chromium",
          "%s/Google/Chrome/Application/chrome.exe", "%s/Microsoft/Edge/Application/msedge.exe")


class PictureError(Exception):
    """Bad input, or no browser: exit 2."""


# ---------------------------------------------------------------- the browser

def find_browser(given=None):
    given = given or os.environ.get("UIXMAP_BROWSER")
    if given:
        if not os.path.isfile(given):
            raise PictureError("There is no browser at %s." % given)
        return given
    for name in NAMES:
        if shutil.which(name):
            return shutil.which(name)
    roots = [os.environ.get(key) for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    for place in PLACES:
        for path in [place % root for root in roots if root] if "%s" in place else [place, os.path.expanduser("~" + place)]:
            if os.path.isfile(path):
                return path
    raise PictureError("No Chrome, Chromium or Edge was found. Name one with --browser FILE, or take the pictures with the "
                       "browser tool of this session: references/gates.md, section 2.")


class Socket:
    """The little of a web socket that the browser needs: text out, text in."""

    def __init__(self, port, path):
        host = "127.0.0.1:%d" % port            # never another computer, whatever the answer of the browser says
        self.sock = socket.create_connection(("127.0.0.1", port), WAIT)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n" % (path, host, key)).encode())
        self.rest = b""
        while b"\r\n\r\n" not in self.rest:
            self.rest += self._more()
        head, _, self.rest = self.rest.partition(b"\r\n\r\n")
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise PictureError("The browser did not answer.")

    def _more(self):
        part = self.sock.recv(1 << 20)
        if not part:
            raise PictureError("The browser closed.")
        return part

    def _take(self, count):
        parts, have = [self.rest], len(self.rest)
        while have < count:
            parts.append(self._more())
            have += len(parts[-1])
        whole = b"".join(parts)
        self.rest = whole[count:]
        return whole[:count]

    def send(self, text, kind=1):
        data, mask = text if isinstance(text, bytes) else text.encode("utf-8"), os.urandom(4)
        size = len(data)
        head = bytes([0x80 | kind]) + (bytes([0x80 | size]) if size < 126 else struct.pack("!BH", 0xFE, size) if size < 65536 else struct.pack("!BQ", 0xFF, size))
        long = (mask * (size // 4 + 1))[:size]
        self.sock.sendall(head + mask + (int.from_bytes(data, "big") ^ int.from_bytes(long, "big")).to_bytes(size, "big"))

    def read(self):
        out = b""
        while True:
            first, second = self._take(2)
            size = second & 127
            size = struct.unpack("!H", self._take(2))[0] if size == 126 else struct.unpack("!Q", self._take(8))[0] if size == 127 else size
            data, kind = self._take(size), first & 15
            if kind == 8:
                raise PictureError("The browser closed.")
            if kind == 9:
                self.send(data, 10)
            elif kind in (0, 1, 2):
                out += data
                if first & 128:
                    return out.decode("utf-8")


class Browser:
    """with Browser(path) as page: one page of an installed browser, in an empty profile that is deleted afterwards."""

    def __init__(self, path):
        self.path, self.count, self.process = path, 0, None

    def __enter__(self):
        self.home = tempfile.mkdtemp(prefix="uixmap-pictures-")
        args = [self.path, "--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + self.home, "--no-first-run", "--no-default-browser-check",
                "--mute-audio", "--disable-extensions", "--disable-background-networking", "--disable-component-update", "--disable-sync",
                "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", "--allow-file-access-from-files", "--force-color-profile=srgb"]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            args.append("--no-sandbox")         # as root, in a container, it does not start otherwise
        try:
            self.process = subprocess.Popen(args + ["about:blank"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            port = self._port()
            local = http.client.HTTPConnection("127.0.0.1", port, timeout=WAIT)      # the browser that was just started, on this computer
            try:
                local.request("GET", "/json/list")
                page = next(one for one in json.load(local.getresponse()) if one.get("type") == "page")
            finally:
                local.close()
            self.socket = Socket(port, page["webSocketDebuggerUrl"][5:].partition("/")[2])
        except BaseException:
            self.__exit__()
            raise
        self.call("Page.enable")
        return self

    def _port(self):
        note, end = os.path.join(self.home, "DevToolsActivePort"), time.monotonic() + WAIT
        while time.monotonic() < end:
            if self.process.poll() is not None:
                raise PictureError("The browser did not start: %s" % self.path)
            try:
                first = Path(note).read_text(encoding="ascii").split("\n")
                if len(first) > 1 and first[0].isdigit():
                    return int(first[0])
            except OSError:
                pass
            time.sleep(0.05)
        raise PictureError("The browser did not start in time: %s" % self.path)

    def __exit__(self, *_):
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        for _ in range(20):                      # the last files of the profile are closed a moment later
            shutil.rmtree(self.home, ignore_errors=True)
            if not os.path.exists(self.home):
                break
            time.sleep(0.1)

    def call(self, method, wait=WAIT, **params):
        self.count += 1
        self.socket.sock.settimeout(wait)
        self.socket.send(json.dumps({"id": self.count, "method": method, "params": params}))
        try:
            while True:
                answer = json.loads(self.socket.read())
                if answer.get("id") == self.count:
                    break
        except socket.timeout:
            raise PictureError("The browser did not answer in time (%s)." % method) from None
        if "error" in answer:
            raise PictureError("%s: %s" % (method, answer["error"].get("message")))
        return answer["result"]

    def js(self, text, *values, wait=WAIT):
        """The value of a JavaScript function called with `values`. It may return a promise."""
        text = "(%s)(%s)" % (text, ",".join(json.dumps(value) for value in values))
        answer = self.call("Runtime.evaluate", wait=wait, expression=text, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in answer:
            raise PictureError("The page stopped: %s" % answer["exceptionDetails"].get("exception", {}).get("description", "unknown")[:300])
        return answer["result"].get("value")

    def size(self, size, touch=False):
        self.call("Emulation.setDeviceMetricsOverride", width=size[0], height=size[1], deviceScaleFactor=1, mobile=touch)
        self.call("Emulation.setTouchEmulationEnabled", enabled=touch)

    def open(self, url):
        self.call("Page.navigate", url=url)
        end = time.monotonic() + WAIT
        while time.monotonic() < end:
            try:
                if self.js("u=>location.href.split('#')[0]===u&&document.readyState==='complete'", url.split("#")[0]):
                    break
            except PictureError:                # the page changes under the question
                pass
            time.sleep(0.05)
        self.js("()=>document.fonts.ready.then(()=>new Promise(go=>setTimeout(go,500)))")

    def picture(self, path, box=None):
        more = {"clip": dict(box, scale=1), "captureBeyondViewport": True} if box else {}
        data = base64.b64decode(self.call("Page.captureScreenshot", format="png", wait=60, **more)["data"])
        uixlib.check_write(path)
        with open(path, "wb") as fh:
            fh.write(data)


# ---------------------------------------------------------------- what the page offers, read from the page itself

OFFERS = """()=>{
  const seen=n=>n.getClientRects().length>0, all=(s,r)=>[...(r||document).querySelectorAll(s)], data=JSON.parse(document.querySelector('#uix-data,#doc-data').textContent);
  const parts=all('.uix-sec').filter(n=>seen(n)&&n.id).map(n=>({id:n.id,title:(n.querySelector('h2')||n).textContent.trim().slice(0,60),folds:n.matches('.uix-leaf'),rows:n.querySelectorAll('tr').length,words:n.textContent.length}));
  return {project:data.project.id,lang:document.documentElement.lang,high:document.documentElement.scrollHeight,parts,menu:!!document.querySelector('#uix-more'),gear:!!document.querySelector('#uix-gear'),
    tools:all('[data-k="set-lang"]').map(n=>n.dataset.v),views:all('[id^="uix-view-"]').map(n=>n.dataset.v),check:!!document.querySelector('#wb-all'),
    screens:(data.screens||[]).map(s=>({id:s.id,states:(s.states||[]).map(one=>one.id)})),axes:(data.axes||[]).map(a=>({id:a.id,values:a.values.map(v=>v.id)})),inLangs:(data.langs||[]).map(l=>l.id||l),themes:all('[data-k="theme"]').map(n=>n.dataset.v).filter(v=>v!=='system'),
    devices:all('#stage .dev').map(n=>n.dataset.dev),fluid:!!document.querySelector('#stage [data-fluid]')};
}"""
SETTLE = "()=>new Promise(go=>setTimeout(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>go(1))),450))"
STORE = "(id,lang,theme)=>{localStorage.clear();localStorage.setItem('uixmap:'+id+':boards',JSON.stringify({v:1,lang,theme,order:[],models:{}}))}"
PRESS = "s=>{const n=document.querySelector(s);if(!n)return false;n.click();return true}"
# A section stands open with its middle under the header, as a reader who scrolled meets it.
INTO = """(id,share)=>{const n=document.getElementById(id);if(n.matches('.uix-leaf')&&n.scrollHeight<130)n.querySelector('header').click();
  return new Promise(go=>setTimeout(()=>{const r=n.getBoundingClientRect();scrollTo({top:scrollY+r.top+r.height*share-200,behavior:'instant'});go(1)},500))}"""
DOWN = "share=>{scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*share,behavior:'instant'})}"
STAGE = """dev=>{const n=document.querySelector('#stage .dev[data-dev="'+dev+'"] .shell')||document.querySelector('#stage .dev .shell');if(!n)return null;
  const r=n.getBoundingClientRect();return {x:Math.max(0,r.left+scrollX-6),y:Math.max(0,r.top+scrollY-6),width:r.width+12,height:r.height+12}}"""


def scenes(offers):
    """[(name, size, language 0 or 1, theme, what is done, what a reader meets there)] for the page itself."""
    longest = sorted(offers["parts"], key=lambda one: (-min(one["rows"], 40), -one["words"]))
    tables, texts = [one for one in longest if one["rows"] > 3][:2], sorted(offers["parts"], key=lambda one: -one["words"])
    reading = (tables + [one for one in texts if one not in tables])[:5]
    out = [("top", WIDE, 0, "light", [], "the first second: header, head of the page and what follows"),
           ("top-dark", SMALL, 1, "dark", [], "the same on a small laptop, other language, dark"),
           ("between", BETWEEN, 0, "light", [], "a width between a phone and a laptop, like a side panel"),
           ("phone", PHONE, 1, "light", [], "the top on a phone")]
    if offers["menu"]:
        out.append(("menu", WIDE, 1, "light", [("down", 0.3), ("press", "#uix-more")], "the menu of the boards, opened after scrolling"))
    if offers["gear"]:
        out.append(("settings", SMALL, 0, "light", [("press", "#uix-gear")], "the settings open"))
    out += [("view-" + view, WIDE, 0, "light", [("press", "#uix-view-" + view), ("down", 0.3)], "the same boards shown as: " + view) for view in offers["views"][1:]]
    if any(one["folds"] for one in offers["parts"]):
        out.append(("folded", WIDE, 0, "light", [("to", offers["parts"][0]["id"])], "every section folded: room, middle lines, counts"))
        out.append(("folded-other", SMALL, 1, "dark", [("to", offers["parts"][0]["id"])], "the same in the other language, dark: on which side stands each arrow, can each line be read"))
    for number, one in enumerate(reading, 1):
        out.append(("inside-%d" % number, WIDE, number % 2, "light", [("into", one["id"], 0.4)], "the middle of the section \"%s\": what is still in sight, and is it clear which column is which" % one["title"]))
    if reading:
        out += [("inside-between", BETWEEN, 1, "dark", [("into", reading[0]["id"], 0.3)], "the same section at the width of a side panel, dark"),
                ("inside-phone", PHONE, 0, "light", [("into", reading[0]["id"], 0.3)], "the same section on a phone")]
    if offers["high"] > 2600 and (not reading or offers["fluid"]):
        out += [("middle", WIDE, 0, "light", [("down", 0.35)], "scrolled a third of the page"), ("later", WIDE, 1, "light", [("down", 0.7)], "scrolled two thirds, other language"),
                ("middle-phone", PHONE, 0, "dark", [("down", 0.35)], "scrolled on a phone, dark")]
    return out + [("end", WIDE, 0, "light", [("down", 1)], "the end of the page")]


def states(offers):
    """[(name, press list, device)]: every state of every screen once; the languages, themes and devices take turns, so each is seen."""
    if offers["fluid"] or not offers["devices"]:
        return []
    out, langs, themes, devices = [], offers["inLangs"] or [None], offers["themes"] or [None], offers["devices"]
    first = [(screen["id"], state) for screen in offers["screens"] for state in screen["states"] or [None]]
    for number, (screen, state) in enumerate(first):
        out.append((screen, state, langs[number % len(langs)], themes[number // len(langs) % len(themes)], None, devices[0]))
    here = first[0] if first else (None, None)
    for axis in offers["axes"]:
        out += [(here[0], here[1], langs[0], themes[0], (axis["id"], value), devices[0]) for value in axis["values"][1:]]
    for number, device in enumerate(devices[1:]):
        for lang in langs[:2]:
            out.append((here[0], here[1], lang, themes[number % len(themes)], None, device))
    return out


def art_scenes(offers):
    """More pictures of a page that shows the parts of the product, when the look carries an idea: three widths in both themes, and one where nothing may move."""
    if not offers["fluid"]:
        return []
    out = [("art-%s-%s" % (word, theme), size, number % 2, theme, [("theme", theme), ("down", 0.4)], "the ideas of the look, %s, %s" % (word, theme))
           for theme in ("light", "dark") for number, (word, size) in enumerate((("wide", WIDE), ("between", BETWEEN), ("phone", PHONE)))]
    return out + [("art-still", WIDE, 0, "light", [("still",), ("down", 0.4)], "the ideas of the look for a person who asked for no movement")]


def art_states(offers):
    """The first screen on every device, in every theme and in both directions: an idea that is missing in one of them is seen beside the others."""
    if offers["fluid"] or not offers["devices"]:
        return []
    screen = (offers["screens"] or [{"id": None, "states": []}])[0]
    state = (screen["states"] or [None])[0]
    return [(screen["id"], state, lang, theme, None, device) for device in offers["devices"] for theme in offers["themes"] or [None] for lang in (offers["inLangs"] or [None])[:2]]


# ---------------------------------------------------------------- every width, and not only the usual ones (LY53)

STEP, WALK, CHANGES = 40, (360, 1560), 6                    # px; the widths of the page; at most so many changes are drawn
RANGES = {"phone": (320, 480), "tablet": (600, 1120), "desktop": (1000, 1920)}
# Which parts stand on which line: when this text changes, the layout changed.
LAYOUT = """()=>{const out=[],line=[];[...document.querySelectorAll('.uix-nav,.uix-gear,#uix-about>*,.grp,.uix-head-s>*:not(svg),.uix-head-n>li,.uix-map>*,.uix-find>*')].forEach((n,at)=>{
  const r=n.getBoundingClientRect();if(!r.width||r.bottom>1400)return;let row=line.findIndex(y=>Math.abs(y-r.top)<14);if(row<0)row=line.push(r.top)-1;out.push(at+':'+row)});return out.join(' ')}"""
MEASURE = """touch=>typeof UIXCHECK==='undefined'||!UIXCHECK.measure?[]:UIXCHECK.measure({device:{touch,touchMin:touch?44:24}},true).issues.map(o=>[o.kind,o.sel,o.msg].join(' | '))
  .concat(document.documentElement.scrollWidth-document.documentElement.clientWidth>1?['side | body | the page scrolls sideways']:[])"""
# The design itself: one frame is made wider step by step, as a window would be.
INSIDE = """async(from,to,step,touch)=>{const f=document.querySelector('#stage .dev iframe');if(!f||!f.contentWindow.UIXCHECK||!f.contentWindow.UIXCHECK.measure)return [];const was=f.getAttribute('style')||'',out=[];
  for(let w=from;w<=to;w+=step){f.style.setProperty('width',w+'px','important');f.style.setProperty('max-width','none','important');await new Promise(go=>setTimeout(go,90));
    const d=f.contentDocument.documentElement;f.contentWindow.UIXCHECK.measure({device:{touch,touchMin:touch?44:24}},false).issues.forEach(o=>out.push([w,[o.kind,o.sel,o.msg].join(' | ')]));
    if(d.scrollWidth-d.clientWidth>1)out.push([w,'side | body | the design scrolls sideways'])}
  if(touch){f.style.setProperty('width',from+80+'px','important');f.style.setProperty('height','640px','important');await new Promise(go=>setTimeout(go,120));
    f.contentWindow.UIXCHECK.measure({device:{touch,touchMin:44}},false).issues.filter(o=>/the bar at the bottom/.test(o.msg)).forEach(o=>out.push([from+80,[o.kind,o.sel,'on a screen 640 px high '+o.msg].join(' | ')]))}
  f.setAttribute('style',was);return out}"""
KIND = "()=>{const f=document.querySelector('#stage .dev');return f?[f.dataset.dev,f.querySelector('.shell').getBoundingClientRect().width>0,f.querySelector('iframe').clientWidth]:null}"


def ranges(found):
    """[(text, first width, last width, how many)] of [(width, text)]; a number inside a text does not make another fault of it."""
    kinds = {}
    for width, text in found:
        kinds.setdefault(re.sub(r"\d+(\.\d+)?", "#", text), [text, []])[1].append(width)
    return [(text, min(at), max(at), len(at)) for text, at in kinds.values()]


def walk(page, url, where, langs, folder, short, offers):
    """Every width once. Returns (faults, pictures of the changes)."""
    faults, sheet = [], None
    # Two languages and two themes in two walks. One language walks twice.
    for lang, theme in ((langs[0], "light"), (langs[-1] if len(langs) < 3 else langs[1], "dark")):
        prepare(page, url, where, lang, theme, (WALK[1], 900))
        found, last, changes = [], None, []
        for width in range(WALK[1], WALK[0] - 1, -STEP):
            page.size((width, 900))
            page.js("()=>new Promise(go=>setTimeout(()=>requestAnimationFrame(()=>go(1)),110))")
            found += [(width, text) for text in page.js(MEASURE, False)]
            now = page.js(LAYOUT)
            if last is not None and now != last:
                changes.append(width)
            last = now
        faults += [dict(zip(("fault", "from", "to", "widths"), row), language="%s %s" % (lang, theme), where="page") for row in ranges(found)]
        if sheet is None and changes:
            sheet = strips(page, url, where, lang, changes, folder, short)
    if not offers["fluid"] and offers["devices"]:
        prepare(page, url, where, langs[0], "light", WIDE)
        for screen in offers["screens"] or [{"id": None}]:
            for device in offers["devices"]:
                for key, value in (("scr", screen["id"]), ("dev", device)):
                    if value is not None:
                        page.js(PRESS, '#wb [data-k="%s"][data-v="%s"]' % (key, value))
                page.js(SETTLE)
                size = (page.js(KIND) or [None, None, 0])[2]
                kind = "phone" if size < 560 else "tablet" if size < 1000 else "desktop"
                if size > 1600:                   # a screen on a wall has one size
                    continue
                rows = page.js(INSIDE, RANGES[kind][0], RANGES[kind][1], STEP if kind != "phone" else 20, kind != "desktop", wait=60)
                faults += [dict(zip(("fault", "from", "to", "widths"), row), language="", where="%s on %s" % (screen["id"] or "the screen", device)) for row in ranges(rows)]
    return faults, [sheet] if sheet else []


def strips(page, url, where, lang, changes, folder, short):
    """One picture: the top of the page just before and just after each change of its layout."""
    loose, rows = tempfile.mkdtemp(prefix="uixmap-widths-"), []
    try:
        for width in changes[:CHANGES]:
            for at in (width + STEP, width):
                prepare(page, url, where, lang, "light", (at, 900))
                file = os.path.join(loose, "%d.png" % at)
                page.picture(file, {"x": 0, "y": 0, "width": at, "height": 560})
                rows.append("<figure><figcaption>%d px</figcaption><img src='%s'></figure>" % (at, Path(file).as_uri()))
        name = os.path.join(loose, "sheet.html")
        Path(name).write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;padding:12px;display:grid;grid-template-columns:1fr 1fr;gap:14px;background:#888;box-sizing:border-box}figure{margin:0}"
                              "figcaption{font:14px/1.5 sans-serif;color:#fff}img{display:block;max-width:100%%}</style>%s" % "".join(rows), encoding="utf-8")
        page.size((1540, 900))
        page.open(Path(name).as_uri())
        high = page.js("()=>Math.ceil(document.body.getBoundingClientRect().height)")
        file = "%s.widths.png" % short
        page.picture(os.path.join(folder, file), {"x": 0, "y": 0, "width": 1540, "height": high})
        return {"file": file, "shows": "the page before and after each width where its layout changes: " + ", ".join("%d" % one for one in changes[:CHANGES]), "size": "1540 x %d" % high}
    finally:
        shutil.rmtree(loose, ignore_errors=True)


# ---------------------------------------------------------------- taking them

def target(project, args):
    """(built file, stem, board id or None, build hash)"""
    dist = project.path("dist")
    if args.board:
        boards = uixlib.read_json(project.path("boards.json")).get("boards") or []
        if not any(one.get("id") == args.board for one in boards):
            raise PictureError('Board "%s" is not in boards.json.' % args.board)
        entry = (uixlib.read_json(project.path("dist/.manifest.json")).get("boards") or {}).get(args.board) or {}
        kind = next(one.get("kind") for one in boards if one.get("id") == args.board)
        stem = uixlib.board_stem(args.board)
        path, build = os.path.join(dist, "index.html" if kind == "index" else stem + ".html"), entry.get("hash")
        if not build:
            raise PictureError("The board was never built.")
    else:
        name = args.page if args.page.endswith(".html") else args.page + ".html"
        if os.path.basename(name) != name:
            raise PictureError("--page is the name of a file in dist, such as index.html.")
        path, stem, build = os.path.join(dist, name), name[:-5], None
    if not os.path.isfile(path):
        raise PictureError("There is no %s. Build first." % path)
    return path, stem, args.board, build or hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(page, url, project_id, lang, theme, size):
    page.call("Emulation.setEmulatedMedia", features=[])
    page.size(size, size == PHONE)
    page.js(STORE, project_id, lang, theme)
    page.open(url)


def run(page, doing):
    """Do what the scene says. The name of what was not there, or None."""
    for step in doing:
        if step[0] == "press" and not page.js(PRESS, step[1]):
            return step[1]
        if step[0] == "theme":                     # of the product; a board without the choice stays as it is
            page.js(PRESS, '#wb [data-k="theme"][data-v="%s"]' % step[1])
        if step[0] == "still":
            page.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        if step[0] == "down":
            page.js(DOWN, step[1])
        if step[0] == "into":
            page.js(INTO, step[1], step[2])
        if step[0] == "to":
            page.js("id=>{scrollTo({top:scrollY+document.getElementById(id).getBoundingClientRect().top-260,behavior:'instant'})}", step[1])
        page.js(SETTLE)
    return None


def take(args, project):
    path, stem, board, build = target(project, args)
    folder, short = project.path("reviews", stem, "seen"), build[:12]
    only = [one for one in (args.only or "").split(",") if one]
    url, notes, taken = Path(path).resolve().as_uri() + "?review=1", [], []
    plain = url.split("?")[0]
    with Browser(find_browser(args.browser)) as page:
        page.size(WIDE)
        page.open(plain)
        offers = page.js(OFFERS)
        langs, where = sorted(offers["tools"] or [offers["lang"]], key=lambda one: one != offers["lang"]), offers["project"]
        ideas = uixlib.art_ideas(project) if board else []
        plan = [one for one in scenes(offers) + (art_scenes(offers) if ideas else []) if not only or one[0] in only]
        shown = [one for one in states(offers)] if not only or "states" in only else []
        if ideas and (not only or "art" in only):
            shown += [one for one in art_states(offers) if one not in shown]
        if args.command == "list":
            rows = [{"name": one[0], "shows": one[5]} for one in plan] + [{"name": "state", "shows": " ".join(str(part) for part in one if part)} for one in shown]
            return 0, {"pictures": rows}, ["%s: %s" % (one["name"], one["shows"]) for one in rows]
        os.makedirs(folder, exist_ok=True)
        for name, size, lang, theme, doing, shows in plan:
            lang = langs[lang % len(langs)]
            prepare(page, plain, where, lang, theme, size)
            missing = run(page, doing)
            if missing:
                notes.append("%s: not taken, the page has no %s" % (name, missing))
                continue
            page.js(SETTLE)
            file = "%s.%s.png" % (short, name)
            page.picture(os.path.join(folder, file))
            taken.append({"file": file, "shows": shows, "size": "%d x %d" % size, "language": lang, "theme": theme})
        if shown:
            taken += sheets(page, plain, where, langs[0], shown, folder, short, max(1, args.most + (ART_MOST if ideas else 0) - len(taken)), notes)
        faults = []
        if not only or "widths" in only:
            faults, drawn = walk(page, plain, where, langs, folder, short, offers)
            taken += drawn
        if board and not only:
            report(page, url, offers, where, langs[0], os.path.join(folder, short + ".txt"), notes)
    lines = ["%s | %s%s | %s, %s" % (one["file"], one["shows"], "", one["size"], "%s %s" % (one.get("language") or "", one.get("theme") or "")) for one in taken]
    data = {"v": 1, "build": build, "folder": folder, "id": short, "pictures": taken, "not_taken": notes, "widths": faults}
    uixlib.write_json(os.path.join(folder, short + ".json"), data)
    told = ["at %d to %d px, %s%s: %s" % (one["from"], one["to"], one["where"], " " + one["language"] if one["language"] else "", one["fault"]) for one in faults]
    return (1 if notes else 0), data, ["id: %s" % short, "folder: %s" % folder] + lines + ["not taken: " + one for one in notes] + told


def sheets(page, url, where, lang, shown, folder, short, room, notes):
    """The states of the product. Small screens stand beside each other, so that two states that look alike are seen at once."""
    prepare(page, url, where, lang, "light", (1900, 1300))
    singles, loose = [], tempfile.mkdtemp(prefix="uixmap-states-")
    try:
        for number, (screen, state, tongue, theme, extra, device) in enumerate(shown):
            wanted = [("scr", screen), ("st", state), ("lang", tongue), ("theme", theme), ("dev", device)] + ([("ax:" + extra[0], extra[1])] if extra else [])
            for key, value in wanted:
                if value is not None:
                    page.js(PRESS, '#wb [data-k="%s"][data-v="%s"]' % (key, value))
            page.js(SETTLE)
            box = page.js(STAGE, device)
            name = " ".join(str(part) for part in (screen, state, "%s=%s" % extra if extra else None, tongue, theme, device) if part)
            if not box or box["width"] < 40:
                notes.append("state %s: nothing was drawn" % name)
                continue
            file = os.path.join(loose, "%03d.png" % number)
            page.picture(file, box)
            singles.append((name, file, box["width"], box["height"]))
            if extra:                             # back to the first value, so that the next one differs in one thing only
                page.js("k=>{const n=document.querySelector('#wb [data-k=\"'+k+'\"]');if(n)n.click()}", "ax:" + extra[0])
        groups, out = [], []
        for one in singles:
            each = 4 if one[2] < one[3] * 0.75 else 2 if one[2] < one[3] * 1.2 else 1
            if groups and groups[-1][0] == each and len(groups[-1][1]) < each:
                groups[-1][1].append(one)
            else:
                groups.append((each, [one]))
        for number, (each, rows) in enumerate(groups, 1):
            if number > room:
                notes += ["state %s: the limit of %d pictures is reached; take it with --only states --most N" % (one[0], room) for one in rows]
                continue
            wide = min(1540, sum(int(one[2]) for one in rows) + 20 * (len(rows) + 1))
            body = "".join('<figure><figcaption>%s</figcaption><img src="%s"></figure>' % (escape(one[0]), Path(one[1]).as_uri()) for one in rows)
            sheet = os.path.join(loose, "sheet.html")
            Path(sheet).write_text('<!doctype html><meta charset="utf-8"><style>body{margin:0;padding:12px;display:flex;gap:16px;align-items:start;background:#888;box-sizing:border-box}figure{margin:0;flex:1 1 0;min-width:0}'
                                   'figcaption{font:13px/1.4 sans-serif;color:#fff;margin-bottom:6px}img{display:block;max-width:100%%}</style>%s' % body, encoding="utf-8")
            page.size((wide, 900))
            page.open(Path(sheet).as_uri() + "?%d" % number)
            high = page.js("()=>Math.ceil(document.body.getBoundingClientRect().height)")
            file = "%s.states-%02d.png" % (short, number)
            page.picture(os.path.join(folder, file), {"x": 0, "y": 0, "width": wide, "height": high})
            out.append({"file": file, "shows": "the product: " + "; ".join(one[0] for one in rows), "size": "%d x %d" % (wide, high)})
        return out
    finally:
        shutil.rmtree(loose, ignore_errors=True)


def escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;")


def report(page, url, offers, where, lang, path, notes):
    """The text of "Copy result" after "Check all", the same that a person would copy."""
    prepare(page, url, where, lang, "light", WIDE)
    page.js("()=>{window.__said='';const keep=text=>{window.__said=text;return Promise.resolve()};try{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:keep}})}catch(e){}}")
    text, end = "", time.monotonic() + CHECK_WAIT
    walks = offers["screens"] and not offers["fluid"]
    if walks:
        page.js(PRESS, "#wb-all")
    while time.monotonic() < end:
        page.js(SETTLE)
        if not walks or page.js("()=>!!document.querySelector('#uix-walk')"):
            page.js(PRESS, "#wb-copy")
            page.js(SETTLE)
            text = page.js("()=>window.__said")
            total = re.search(r"^total: \d+ issues, (\d+) of (\d+) frames answered", text or "", re.M)
            if total and total.group(1) == total.group(2):
                break
    if text:
        uixlib.write_text(path, text if text.endswith("\n") else text + "\n")
    else:
        notes.append("self-check: the page gave no report")


def parser():
    top = argparse.ArgumentParser(prog="pictures.py", description="Pictures of a built board for the reviewers.")
    commands = top.add_subparsers(dest="command", required=True)
    for name, text in (("take", "take the pictures and the self-check"), ("list", "say what would be taken")):
        one = commands.add_parser(name, help=text)
        what = one.add_mutually_exclusive_group(required=True)
        what.add_argument("--board", metavar="ID")
        what.add_argument("--page", metavar="FILE", help="a page that the engine draws, such as index.html")
        one.add_argument("--only", metavar="NAME,NAME", help="names from list; states for the sheets of the product, art for the first screen everywhere")
        one.add_argument("--most", type=int, default=MOST, metavar="N", help="at most so many pictures (%d)" % MOST)
        one.add_argument("--browser", metavar="FILE")
        one.add_argument("--project", metavar="DIR")
        one.add_argument("--json", action="store_true")
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        code, data, lines = take(args, uixlib.find_project(args.project))
    except (PictureError, uixlib.NoProject, uixlib.BadJson, OSError) as err:
        sys.stderr.write("%s\n" % err)
        return 2
    sys.stdout.buffer.write(((json.dumps(data, ensure_ascii=False, indent=1) if args.json else "\n".join(lines)) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main())
