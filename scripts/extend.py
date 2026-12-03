"""Add this fork's glyphs and features to the designspace built from upstream's sources.

Every master gets the same glyphs, derived from that master's own outlines,
so the masters stay interpolation-compatible.
"""

import math

from fontTools.pens.pointPen import ReverseContourPointPen
from fontTools.pens.transformPen import TransformPointPen
from glyphsLib.glyphdata import get_glyph
from ufoLib2.objects import Component

FIGURES = "zero one two three four five six seven eight nine".split()

# Combining marks below, derived from the marks above with the same shape.
BELOW_MARKS = {
    "macronbelowcomb": (0x0331, "macroncomb"),
    "brevebelowcomb": (0x032E, "brevecomb"),
}

# Spaces' widths in em. The word joiner only keeps words together.
SPACES = {"thinspace": 0.2, "hairspace": 0.1, "narrownbspace": 0.2, "wordjoiner": 0}

# Letters for Semitic transliteration, built from a base letter and a mark.
# Names here and below follow the Glyphs app's glyph data.
LETTERS = {
    "Ddotbelow": (0x1E0C, "D", "dotbelowcomb"),
    "ddotbelow": (0x1E0D, "d", "dotbelowcomb"),
    "Hdotbelow": (0x1E24, "H", "dotbelowcomb"),
    "hdotbelow": (0x1E25, "h", "dotbelowcomb"),
    "Kdotbelow": (0x1E32, "K", "dotbelowcomb"),
    "kdotbelow": (0x1E33, "k", "dotbelowcomb"),
    "Sdotbelow": (0x1E62, "S", "dotbelowcomb"),
    "sdotbelow": (0x1E63, "s", "dotbelowcomb"),
    "Tdotbelow": (0x1E6C, "T", "dotbelowcomb"),
    "tdotbelow": (0x1E6D, "t", "dotbelowcomb"),
    "Zdotbelow": (0x1E92, "Z", "dotbelowcomb"),
    "zdotbelow": (0x1E93, "z", "dotbelowcomb"),
    "Bmacronbelow": (0x1E06, "B", "macronbelowcomb"),
    "bmacronbelow": (0x1E07, "b", "macronbelowcomb"),
    "Dmacronbelow": (0x1E0E, "D", "macronbelowcomb"),
    "dmacronbelow": (0x1E0F, "d", "macronbelowcomb"),
    "Kmacronbelow": (0x1E34, "K", "macronbelowcomb"),
    "kmacronbelow": (0x1E35, "k", "macronbelowcomb"),
    "Tmacronbelow": (0x1E6E, "T", "macronbelowcomb"),
    "tmacronbelow": (0x1E6F, "t", "macronbelowcomb"),
    "hmacronbelow": (0x1E96, "h", "macronbelowcomb"),
    "Hbrevebelow": (0x1E2A, "H", "brevebelowcomb"),
    "hbrevebelow": (0x1E2B, "h", "brevebelowcomb"),
}


def extend(designspace):
    for source in designspace.sources:
        font = source.font
        for name, (unicode, above) in BELOW_MARKS.items():
            add_below_mark(font, name, unicode, above)
        for name, (unicode, base, mark) in LETTERS.items():
            add_composite(font, name, [unicode], base, mark)
            # Stylistic set 3 has round dots.
            if mark == "dotbelowcomb":
                add_composite(font, f"{name}.ss03", [], base, "dotbelowcomb.ss03")
        add_modifiers(font)
        add_features(font)
        add_superiors_and_inferiors(font)
        add_spaces_and_symbols(font)


def add_below_mark(font, name, unicode, above_name):
    """Move a mark from above the x-height to as far below the baseline as dotbelowcomb."""
    above = font[above_name]
    t = slant(font)
    # Follow the italic slant, so the mark keeps its place on the letter's axis.
    dy = font["dotbelowcomb"].getBounds(font).yMax - above.getBounds(font).yMax
    glyph = new_glyph(font, name, [unicode], "mark")
    above.drawPoints(TransformPointPen(glyph.getPointPen(), (1, 0, 0, 1, dy * t, dy)))
    attach = anchor(above, "_top")
    x = attach.x - attach.y * t
    y = glyph.getBounds(font).yMin
    glyph.appendAnchor({"name": "_bottom", "x": round(x), "y": 0})
    glyph.appendAnchor({"name": "bottom", "x": round(x + y * t), "y": y})


def add_modifiers(font):
    """Add the modifier letters and glottal stops used in transliteration."""
    question = font["question"]
    # The question mark's hook, with its stem run down to the baseline.
    hook = unslanted(font, question.contours[0])
    assert hook[0][1] == hook[1][1] and hook[0][2] == hook[1][2] == "line", hook[:2]
    hook[0] = (hook[0][0], 0, "line")
    hook[1] = (hook[1][0], 0, "line")
    add_outline(font, "glottalstop", 0x0294, [hook], sidebearings(font, question))
    add_outline(font, "glottalstopreversed", 0x0295, [mirror(hook)],
                sidebearings(font, question)[::-1], reverse=True)

    # ʾ (alef) and ʿ (ayin): half rings as tall as a straight quote. At its
    # full stem, the black weight's counter closes up, so the stroke is
    # thinner, about as open as the ring accent's.
    quote = font["quotesingle"]
    ((x0, bottom, _), (x1, *_), *_) = unslanted(font, quote.contours[0])
    stroke, radius = 0.75 * (x1 - x0), (font.info.capHeight - bottom) / 2
    ring = half_ring(radius, radius - stroke, font.info.capHeight - radius)
    add_outline(font, "ringhalfright", 0x02BE, [ring], sidebearings(font, quote))
    add_outline(font, "ringhalfleft", 0x02BF, [mirror(ring)], sidebearings(font, quote),
                reverse=True)

    # ʹ and ʺ: straight quotes, tapered and leaned into primes.
    for name, unicode, source in [("primemod", 0x02B9, quote),
                                  ("doubleprimemod", 0x02BA, font["quotedbl"])]:
        add_outline(font, name, unicode, [prime(unslanted(font, c)) for c in source.contours],
                    sidebearings(font, source))

    # ʼ and ʻ look like the curly quotes.
    for name, unicode, base in [("apostrophemod", 0x02BC, "quoteright"),
                                ("commaturnedmod", 0x02BB, "quoteleft")]:
        glyph = new_glyph(font, name, [unicode], "base")
        glyph.width = font[base].width
        glyph.components.append(component(base, 0))
        join_kerning_groups(font, base, name)

    # IPA ɛ and ɣ are the Greek ε and γ, and the stress mark ˈ is the
    # straight quote, which already reaches the cap height.
    for name, base in [("eopen", "epsilon"), ("gamma-latin", "gamma"),
                       ("verticallinemod", "quotesingle")]:
        add_alias(font, name, base)
        for a in font[base].anchors:
            font[name].appendAnchor({"name": a.name, "x": a.x, "y": a.y})
        join_kerning_groups(font, base, name)


def add_superiors_and_inferiors(font):
    """Complete the superior figures, and add inferiors, with sups, subs, and sinf.

    The font has only ¹²³⁴. The numerators are the same size, so raised to
    the superiors' height, they make the rest. Inferiors are the
    denominators, lowered as far below the baseline. ²³⁴ are spaced looser
    than the numerators, so the new superiors get their extra space too.
    """
    t = slant(font)
    rise = font["onesuperior"].getBounds(font).yMin - font["one.numr"].getBounds(font).yMin

    def space(name):
        bounds = font[name].getBounds(font)
        return font[name].width - (bounds.xMax - bounds.xMin)

    pad = round(sum(space(f + "superior") - space(f + ".numr")
                    for f in ("two", "three", "four")) / 6)
    sups, subs = [], []
    for figure in FIGURES:
        for suffix, source, dy, side, rules in [("superior", ".numr", rise, pad, sups),
                                                ("inferior", ".dnom", -rise, 0, subs)]:
            name = figure + suffix
            if name in font:
                continue
            glyph = new_glyph(font, name, [codepoint(name)], "base")
            glyph.width = font[figure + source].width + 2 * side
            glyph.components.append(component(figure + source, round(dy * t) + side, dy))
            rules.append(f"sub {figure} by {name};\n")
    text = replace_once(font.features.text, "\n} sups;", "\n" + "".join(sups) + "} sups;")
    subs = "".join(subs)
    font.features.text = replace_once(
        text, "feature numr {",
        f"feature subs {{\n{subs}}} subs;\n\nfeature sinf {{\n{subs}}} sinf;\n\nfeature numr {{")


def add_spaces_and_symbols(font):
    """Add spaces, the primes ′ and ″, and the midline ellipsis ⋯."""
    for name, width in SPACES.items():
        new_glyph(font, name, [codepoint(name)], "base").width = round(
            width * font.info.unitsPerEm)
    add_alias(font, "minute", "primemod")
    add_alias(font, "second", "doubleprimemod")
    # Centered on the minus sign, the math axis.
    minus, dots = font["minus"].getBounds(font), font["ellipsis"].getBounds(font)
    dy = round((minus.yMin + minus.yMax - dots.yMin - dots.yMax) / 2)
    add_alias(font, "midlinehorizontalellipsis", "ellipsis", round(dy * slant(font)), dy)


def add_alias(font, name, base, dx=0, dy=0):
    glyph = new_glyph(font, name, [codepoint(name)], "base")
    glyph.width = font[base].width
    glyph.components.append(component(base, dx, dy))


def codepoint(name):
    return int(get_glyph(name).unicode, 16)


def add_outline(font, name, unicode, contours, sidebearings, reverse=False):
    """Add a glyph from unslanted (x, y, type) contours, slanted to the italic angle."""
    t = slant(font)
    glyph = new_glyph(font, name, [unicode], "base")
    pen = glyph.getPointPen()
    if reverse:
        pen = ReverseContourPointPen(pen)
    for contour in contours:
        pen.beginPath()
        for x, y, type in contour:
            pen.addPoint((round(x + y * t), round(y)), type)
        pen.endPath()
    left, right = sidebearings
    bounds = glyph.getBounds(font)
    glyph.move((left - bounds.xMin, 0))
    glyph.width = round(left + bounds.xMax - bounds.xMin + right)


def half_ring(outer, inner, cy):
    """The right half of a ring centered on (0, cy), counterclockwise."""
    k = 0.5523  # Control point distance for a quarter circle
    def arc(r, sign):
        return [(0, cy - sign * r, "line" if sign > 0 else "curve"),
                (k * r, cy - sign * r, None), (r, cy - sign * k * r, None), (r, cy, "curve"),
                (r, cy + sign * k * r, None), (k * r, cy + sign * r, None)]
    outer_arc, inner_arc = arc(outer, 1), arc(inner, -1)
    # The outer arc ends at the top; the inner arc runs from the top back down.
    return (outer_arc + [(0, cy + outer, "curve"), (0, cy + inner, "line")]
            + inner_arc[1:] + [(0, cy - inner, "curve")])


def prime(contour, taper=0.5, lean=math.tan(math.radians(15))):
    """Narrow a straight quote's stem toward its foot, and lean it right."""
    xs, ys = [x for x, _, _ in contour], [y for _, y, _ in contour]
    cx, bottom, height = sum(xs) / len(xs), min(ys), max(ys) - min(ys)
    return [(cx + (x - cx) * (taper + (1 - taper) * (y - bottom) / height) + (y - bottom) * lean,
             y, type) for x, y, type in contour]


def mirror(contour):
    return [(-x, y, type) for x, y, type in contour]


def unslanted(font, contour):
    t = slant(font)
    return [(p.x - p.y * t, p.y, p.type) for p in contour]


def sidebearings(font, glyph):
    bounds = glyph.getBounds(font)
    return bounds.xMin, glyph.width - bounds.xMax


def slant(font):
    return math.tan(math.radians(-(font.info.italicAngle or 0)))


def add_composite(font, name, unicodes, base_name, mark_name):
    """Attach a mark below a base letter, and join the letter's kerning groups."""
    base, mark = font[base_name], font[mark_name]
    dx = anchor(base, "bottom").x - anchor(mark, "_bottom").x
    glyph = new_glyph(font, name, unicodes, "base")
    glyph.width = base.width
    glyph.components.append(component(base_name, 0))
    glyph.components.append(component(mark_name, dx))
    # Keep the base's anchors, with "bottom" moved below the mark, so further
    # marks stack.
    for a in base.anchors:
        if a.name != "bottom":
            glyph.appendAnchor({"name": a.name, "x": a.x, "y": a.y})
    stacked = anchor(mark, "bottom")
    glyph.appendAnchor({"name": "bottom", "x": stacked.x + dx, "y": stacked.y})
    join_kerning_groups(font, base_name, name)


def join_kerning_groups(font, member, name):
    for members in font.groups.values():
        if member in members:
            members.append(name)


def add_features(font):
    letters = [n for n in font.lib["public.glyphOrder"] if n.split(".")[0] in LETTERS]
    uppercase = [n for n in letters if n[0].isupper()]
    ss03 = "".join(f"sub {n.removesuffix('.ss03')} by {n};\n" for n in letters if n.endswith(".ss03"))
    text = font.features.text
    text = replace_once(text, "@Uppercase = [ ", "@Uppercase = [ " + "".join(n + " " for n in uppercase))
    text = replace_once(text, "\n} ss03;", "\n" + ss03 + "} ss03;")
    font.features.text = text


def new_glyph(font, name, unicodes, category):
    assert name not in font, name
    glyph = font.newGlyph(name)
    glyph.unicodes = unicodes
    font.lib["public.glyphOrder"].append(name)
    font.lib["public.openTypeCategories"][name] = category
    return glyph


def anchor(glyph, name):
    (a,) = [a for a in glyph.anchors if a.name == name]
    return a


def component(name, dx, dy=0):
    return Component(name, (1, 0, 0, 1, dx, dy))


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)
