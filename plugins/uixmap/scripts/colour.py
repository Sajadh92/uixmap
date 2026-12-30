"""Colour maths of the UIX-Map engine: OKLCH, contrast, ramps, status colours and the action colour.

Every input and output is an 8-bit colour ("#rrggbb" or four ints). Numbers that are a matter of
taste come from data/colour-defaults.json. A target that cannot be met raises ColourError.
"""
import sys

sys.dont_write_bytecode = True

import math

import uixlib

STEPS = ("50", "100", "200", "300", "400", "500", "600", "700", "800", "900", "950")
ROLES = ("danger", "warning", "success", "info", "link", "secondary")
WHITE = "#ffffff"
TEXT_MIN = 4.5      # WCAG 1.4.3
CONTROL_MIN = 3     # WCAG 1.4.11


class ColourError(Exception):
    """A colour target cannot be met. The message names the role, the theme and the value."""


class Scale(dict):
    """Step -> hex. Remembers the colour it was made from (`source`) and its step (`step`)."""

    def __init__(self, values, source, step):
        super().__init__(values)
        self.source = source
        self.step = step


# ---------------------------------------------------------------- colour spaces

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def gam(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def hex2rgb(h):
    return [c / 255 for c in uixlib.rgba_from_hex(h)[:3]]


def rgb2oklab(rgb):
    r, g, b = [lin(x) for x in rgb]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = [x ** (1 / 3) for x in (l, m, s)]
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab2lrgb(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def lch2lab(L, C, H):
    return L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H))


def hex2lch(h):
    L, a, b = rgb2oklab(hex2rgb(h))
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def ingamut(L, C, H, eps=1e-4):
    return all(-eps <= x <= 1 + eps for x in oklab2lrgb(*lch2lab(L, C, H)))


def fit(L, C, H):
    """(largest chroma up to C inside sRGB at this L and H, True when it was reduced)."""
    if ingamut(L, C, H):
        return C, False
    lo, hi = 0, C
    for _ in range(30):
        mid = (lo + hi) / 2
        if ingamut(L, mid, H):
            lo = mid
        else:
            hi = mid
    return lo, True


def cmax(L, H):
    """The largest chroma inside sRGB at this L and H."""
    return fit(L, 0.5, H)[0]


def to_hex(L, C, H):
    rgb = [gam(min(1, max(0, x))) for x in oklab2lrgb(*lch2lab(L, C, H))]
    return "#" + "".join("%02x" % round(min(1, max(0, x)) * 255) for x in rgb)


def hd(a, b):
    """Distance between two hues in degrees."""
    d = abs(a - b) % 360
    return min(d, 360 - d)


def dE(h1, h2):
    """Distance between two colours in OKLab."""
    return math.dist(rgb2oklab(hex2rgb(h1)), rgb2oklab(hex2rgb(h2)))


# ---------------------------------------------------------------- contrast

def _rgba(colour):
    if isinstance(colour, str):
        return uixlib.rgba_from_hex(colour)
    return tuple(colour) if len(colour) == 4 else tuple(colour) + (255,)


def lum(colour):
    """Relative luminance (WCAG) of a hex colour or of 8-bit ints."""
    r, g, b = [lin(c / 255) for c in _rgba(colour)[:3]]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def blend(fg_rgba, bg_rgba):
    """fg over an opaque bg, as 8-bit ints."""
    fg, bg = _rgba(fg_rgba), _rgba(bg_rgba)
    if bg[3] != 255:
        raise ValueError("The background %r has alpha. Blend it over the page first." % (bg,))
    return tuple((f * fg[3] + b * (255 - fg[3]) + 127) // 255 for f, b in zip(fg[:3], bg[:3])) + (255,)


def contrast(fg_rgba, bg_rgba):
    """WCAG contrast ratio, not rounded. fg alpha is blended over bg first; bg must be opaque."""
    a, b = lum(blend(fg_rgba, bg_rgba)), lum(bg_rgba)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


# ---------------------------------------------------------------- ramps

def _brand(brand_hex):
    r, g, b, a = uixlib.rgba_from_hex(brand_hex)
    if a != 255:
        raise ValueError("The brand colour %s has alpha. Give #rrggbb." % brand_hex)
    return uixlib.hex_from_rgba((r, g, b, 255))


def _check_ramp(ramp, name):
    light = [hex2lch(ramp[step])[0] for step in STEPS]
    for at in range(1, len(STEPS)):
        if light[at] >= light[at - 1]:
            raise ColourError("The %s ramp does not get darker from step %s to %s (%s, %s)."
                              % (name, STEPS[at - 1], STEPS[at], ramp[STEPS[at - 1]], ramp[STEPS[at]]))
    return ramp


def scale(brand_hex, defaults, name="brand"):
    """11 steps from light to dark. The given colour stays as it is, at the step with the nearest L."""
    source = _brand(brand_hex)
    ladder, last = defaults["ladder"], len(STEPS) - 1
    bL, bC, bH = hex2lch(source)
    grey = bC < defaults["greyBelow"]
    room = 0 if grey else cmax(bL, bH)
    share = min(1, bC / room) if room else 0
    home = min(range(len(STEPS)), key=lambda at: abs(ladder[at] - bL))
    values = {}
    for at, step in enumerate(STEPS):
        if at == home:
            values[step] = source
            continue
        end = 0 if at < home else last
        L = bL + (ladder[end] - bL) * (at - home) / (end - home)
        values[step] = to_hex(L, share * cmax(L, bH) if share else 0, bH)
    return _check_ramp(Scale(values, source, STEPS[home]), name)


def neutral(brand_hex, defaults):
    """11 greys with a little of the brand hue; pure greys when the brand is a grey."""
    source = _brand(brand_hex)
    _, bC, bH = hex2lch(source)
    chroma = 0 if bC < defaults["greyBelow"] else defaults["neutralChroma"]
    values = {step: to_hex(L, fit(L, chroma, bH)[0], bH) for step, L in zip(STEPS, defaults["neutralLadder"])}
    return _check_ramp(Scale(values, values["500"], "500"), "neutral")


def _role_hue(role, bC, bH, guard, grey_below):
    if bC < grey_below or role["lo"] == role["hi"] or hd(bH, role["hue"]) >= guard:
        return role["hue"]
    return max((role["lo"], role["hi"]), key=lambda edge: hd(bH, edge))


def _role_solid(name, role, chroma, hue, shift, others, floor, ink):
    """The fill of one role: nearest to its own L, readable, and far enough from the other colours."""
    low, high = role["range"]
    start = min(high, max(low, role["solid"] + shift))
    on = WHITE if role["on"] == "white" else ink
    tries = []
    for at in range(int(round((high - low) / 0.01)) + 1):
        L = low + at * 0.01
        value = to_hex(L, fit(L, chroma, hue)[0], hue)
        if contrast(on, value) >= TEXT_MIN:
            tries.append((abs(L - start), L, value))
    if not tries:
        raise ColourError("No %s fill between L %.2f and %.2f reaches %s:1 with its label %s."
                          % (name, low, high, TEXT_MIN, on))
    near = {value: min(dE(value, other) for other in others) for _, _, value in tries}
    free = [t for t in tries if near[t[2]] >= floor]
    return min(free)[2] if free else max(tries, key=lambda t: near[t[2]])[2]


def roles(brand_hex, defaults):
    """({role: ramp}, collisions). The fill of a role is ramp.source.

    collisions lists the pairs that are still closer than the dE floor: {"a", "b", "dE"}.
    """
    source = _brand(brand_hex)
    bL, bC, bH = hex2lch(source)
    rule, light = defaults["roleChroma"], defaults["roleLight"]
    k = min(rule["max"], max(rule["min"], bC / rule["ref"])) if bC >= rule["greyBelow"] else rule["grey"]
    shift = min(light["max"], max(-light["max"], (bL - light["mid"]) * light["gain"]))
    ink = neutral(source, defaults)["950"]
    solids, ramps, collisions = {"brand": source}, {}, []
    for name in ROLES:
        role = defaults["roles"][name]
        hue = role["hue"] if name == "secondary" else _role_hue(role, bC, bH, defaults["hueGuard"], rule["greyBelow"])
        chroma = role["chroma"] * (1 if name == "secondary" else k)
        solid = _role_solid(name, role, chroma, hue, shift, list(solids.values()), defaults["dEFloor"], ink)
        collisions += collide({name: solid}, solids, defaults)
        solids[name] = solid
        ramps[name] = scale(solid, defaults, name)
    return ramps, collisions


def collide(new, old, defaults):
    """[{"a", "b", "dE"}] for each colour of `new` that is closer than the floor to one of `old`."""
    return [{"a": a, "b": b, "dE": round(dE(other, value), 3)} for b, value in new.items()
            for a, other in old.items() if dE(other, value) < defaults["dEFloor"]]


# ---------------------------------------------------------------- picking steps

def _source(ramp):
    return getattr(ramp, "source", ramp["500"])


def _by_distance(ramp):
    """Steps from the nearest to the farthest from the source colour."""
    L = hex2lch(_source(ramp))[0]
    return sorted((step for step in STEPS if step in ramp),
                  key=lambda step: (ramp[step] != _source(ramp), abs(hex2lch(ramp[step])[0] - L)))


def text_step(ramp, backgrounds, least=TEXT_MIN, name="text", theme="", start=None):
    """The step to write or draw with: `least` on every background, nearest to the source.

    With `start` the search begins there and goes toward more contrast only.
    """
    order = _by_distance(ramp)
    if start:
        toward = -1 if lum(backgrounds[0]) < 0.18 else 1
        order = list(STEPS)[STEPS.index(start)::toward]
    for step in order:
        if min(contrast(ramp[step], bg) for bg in backgrounds) >= least:
            return step
    raise ColourError("%s in theme \"%s\": no step reaches %s:1 on %s."
                      % (name, theme, least, " and ".join(map(_hex, backgrounds))))


def _hex(colour):
    return colour if isinstance(colour, str) else uixlib.hex_from_rgba(colour)


def fill_step(ramp, backgrounds, defaults, name="fill", theme="", ink=None, avoid=()):
    """(step, "fixed.white" or "neutral.950") of a filled control.

    The label reaches 4.5 on the fill and the fill reaches 3 on every background. A dark label
    needs a light fill (L of darkInkL or more). Steps far enough from the `avoid` colours come first,
    then the step nearest to the source.
    """
    ink = ink or neutral(_source(ramp), defaults)["950"]
    fits = []
    for order, step in enumerate(_by_distance(ramp)):
        value = ramp[step]
        if backgrounds and min(contrast(value, bg) for bg in backgrounds) < CONTROL_MIN:
            continue
        if contrast(WHITE, value) >= TEXT_MIN:
            on = "fixed.white"
        elif hex2lch(value)[0] >= defaults["darkInkL"] and contrast(ink, value) >= TEXT_MIN:
            on = "neutral.950"
        else:
            continue
        near = min([dE(value, other) for other in avoid] or [9])
        fits.append(((near < defaults["dEFloor"], order), step, on))
    if not fits:
        raise ColourError("%s in theme \"%s\": no step of the ramp of %s has a label of %s:1 and also %s:1 against %s."
                          % (name, theme, _source(ramp), TEXT_MIN, CONTROL_MIN, " and ".join(map(_hex, backgrounds))))
    _, step, on = min(fits)
    return step, on


BUTTONS = ("brand", "deep")


def action(scale_map, page_hex, defaults, surface_hex=None, theme="", ink=None, button="deep"):
    """The main button: {"step", "on", "edge", "same_as_brand"}. ColourError when no step fits.

    A light brand colour on a light page reads well with a dark label, and only its shape is hard to see. With
    `button` "brand" it stays the button, and `edge` is a darker step that draws the shape. With "deep" the button
    itself is the darker step. In every other case both answers are the same and the edge is the fill.
    """
    backgrounds = [page_hex] + ([surface_hex] if surface_hex else [])
    source = _source(scale_map)
    own = next(step for step in STEPS if scale_map[step] == source) if source in scale_map.values() else None
    ink = ink or neutral(source, defaults)["950"]
    if (button == "brand" and own and lum(page_hex) > 0.5 and contrast(ink, source) >= TEXT_MIN
            and min(contrast(source, bg) for bg in backgrounds) < CONTROL_MIN):
        return {"step": own, "on": "neutral.950", "same_as_brand": True,
                "edge": text_step(scale_map, backgrounds, CONTROL_MIN, "action.edge", theme)}
    step, on = fill_step(scale_map, backgrounds, defaults, "action", theme, ink)
    return {"step": step, "on": on, "edge": step, "same_as_brand": scale_map[step] == source}


# ---------------------------------------------------------------- one theme

def _ref(name):
    return {"$value": "{color.%s}" % name}


def theme_tokens(ramps, kind, defaults, theme="", button="brand"):
    """(semantic tokens of one theme, notes). ramps: every ramp by name, plus "fixed".

    kind: light, dark or dim. button: see action. Every value is a reference to a ramp step.
    """
    look, notes = defaults["themes"][kind], []
    theme = theme or kind

    def value(name):
        ramp, _, step = name.partition(".")
        return ramps[ramp][step]

    grey, ink = ramps["neutral"], ramps["neutral"]["950"]
    page, surface = value(look["page"]), value(look["surface"])
    base = [page, surface]

    def grey_step(name, start, least):
        return _ref("neutral." + text_step(grey, base, least, name, theme, look[start]))

    act = action(ramps["brand"], page, defaults, surface, theme, ink, button)
    fill = ramps["brand"][act["step"]]
    if not act["same_as_brand"]:
        notes.append("Theme \"%s\": the button uses brand.%s %s, because the brand colour %s does not reach %s:1 with "
                     "its label and %s:1 with the page and the surface."
                     % (theme, act["step"], fill, _source(ramps["brand"]), TEXT_MIN, CONTROL_MIN))
    if act["edge"] != act["step"]:
        notes.append("Theme \"%s\": the button keeps the brand colour %s with a dark label, and an edge of brand.%s %s, "
                     "because the brand colour alone does not reach %s:1 with the page. The other way is --button deep."
                     % (theme, fill, act["edge"], ramps["brand"][act["edge"]], CONTROL_MIN))
    status, used = {}, [fill]
    for name in ROLES[:4]:
        ramp = ramps[name]
        soft = min(STEPS, key=lambda step: abs(hex2lch(ramp[step])[0] - look["soft"]))
        text = text_step(ramp, [ramp[soft]] + base, TEXT_MIN, "status.%s.text" % name, theme)
        # A yellow that still looks like a warning cannot reach 3:1 on a light page.
        stands = defaults["roles"][name]["on"] == "white"
        solid, on = fill_step(ramp, base if stands else [], defaults, "status.%s.solid" % name, theme, ink, used)
        low = min(contrast(ramp[solid], bg) for bg in base)
        if low < CONTROL_MIN:
            notes.append("Theme \"%s\": the %s fill %s is only %.2f:1 against the page or the surface. Give it a border, "
                         "or an icon and text." % (theme, name, ramp[solid], int(low * 100) / 100))
        used.append(ramp[solid])
        status[name] = {"bg": _ref("%s.%s" % (name, soft)), "text": _ref("%s.%s" % (name, text)),
                        "solid": _ref("%s.%s" % (name, solid)), "on": _ref(on)}
    tokens = {
        "bg": {"page": _ref(look["page"]), "surface": _ref(look["surface"])},
        "text": {"main": grey_step("text.main", "text", TEXT_MIN),
                 "muted": grey_step("text.muted", "muted", TEXT_MIN)},
        "border": {"main": grey_step("border.main", "border", CONTROL_MIN)},
        "action": {"bg": _ref("brand." + act["step"]), "text": _ref(act["on"]),
                   "edge": _ref("brand." + act["edge"])},
        "status": status,
        "link": {"text": _ref("link." + text_step(ramps["link"], base, TEXT_MIN, "link.text", theme))},
        "focus": {"ring": _ref("brand." + text_step(ramps["brand"], base, CONTROL_MIN, "focus.ring", theme))},
        "scrim": {"$value": {"ref": "{color.fixed.black}", "alpha": look["scrim"]}}}
    return tokens, notes


def buttons(ramps, kinds, defaults):
    """The themes where the owner has a choice: [{"theme", "brand": {bg, text, edge}, "deep": {bg, text, edge}}]."""
    rows = []
    for theme, kind in kinds:
        look, row = defaults["themes"][kind], {"theme": theme}
        page, surface = [ramps[name.split(".")[0]][name.split(".")[1]] for name in (look["page"], look["surface"])]
        for way in BUTTONS:
            act = action(ramps["brand"], page, defaults, surface, theme, ramps["neutral"]["950"], way)
            ramp, step = act["on"].split(".")
            row[way] = {"bg": ramps["brand"][act["step"]], "text": ramps[ramp][step], "edge": ramps["brand"][act["edge"]]}
        if row["brand"] != row["deep"]:
            rows.append(row)
    return rows


def pairs():
    """The colour pairs that the tokens of theme_tokens are used in."""
    rows = [("text.main", "bg.page", TEXT_MIN, "body text"), ("text.main", "bg.surface", TEXT_MIN, "text on a card"),
            ("text.muted", "bg.page", TEXT_MIN, "help text"), ("text.muted", "bg.surface", TEXT_MIN, "help text on a card"),
            ("link.text", "bg.page", TEXT_MIN, "link"), ("link.text", "bg.surface", TEXT_MIN, "link on a card"),
            ("action.text", "action.bg", TEXT_MIN, "button label"), ("action.edge", "bg.page", 3, "edge of a button against page"),
            ("action.edge", "bg.surface", 3, "edge of a button on a card"), ("border.main", "bg.page", 3, "field border"),
            ("border.main", "bg.surface", 3, "field border on a card"), ("focus.ring", "bg.page", 3, "focus ring"),
            ("focus.ring", "bg.surface", 3, "focus ring on a card")]
    for name in ROLES[:4]:
        path = "status.%s." % name
        rows += [(path + "text", path + "bg", TEXT_MIN, name + " message"),
                 (path + "text", "bg.page", TEXT_MIN, name + " text"),
                 (path + "text", "bg.surface", TEXT_MIN, name + " text on a card"),
                 (path + "on", path + "solid", TEXT_MIN, name + " fill label")]
        if name != "warning":       # theme_tokens writes a note about the warning fill
            rows += [(path + "solid", "bg.page", 3, name + " fill against page"),
                     (path + "solid", "bg.surface", 3, name + " fill on a card")]
    return [{"fg": fg, "bg": bg, "min": least, "use": use} for fg, bg, least, use in rows]
