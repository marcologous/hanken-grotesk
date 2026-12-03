"""Add this fork's glyphs and features to the designspace built from upstream's sources.

Every master gets the same glyphs, derived from that master's own outlines,
so the masters stay interpolation-compatible.
"""

import math

from fontTools.pens.transformPen import TransformPointPen
from ufoLib2.objects import Component

# Combining marks below, derived from the marks above with the same shape.
BELOW_MARKS = {
    "macronbelowcomb": (0x0331, "macroncomb"),
    "brevebelowcomb": (0x032E, "brevecomb"),
}

# Letters for Semitic transliteration, built from a base letter and a mark.
# Names follow the Glyphs app's glyph data.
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
    "Blinebelow": (0x1E06, "B", "macronbelowcomb"),
    "blinebelow": (0x1E07, "b", "macronbelowcomb"),
    "Dlinebelow": (0x1E0E, "D", "macronbelowcomb"),
    "dlinebelow": (0x1E0F, "d", "macronbelowcomb"),
    "Klinebelow": (0x1E34, "K", "macronbelowcomb"),
    "klinebelow": (0x1E35, "k", "macronbelowcomb"),
    "Tlinebelow": (0x1E6E, "T", "macronbelowcomb"),
    "tlinebelow": (0x1E6F, "t", "macronbelowcomb"),
    "hlinebelow": (0x1E96, "h", "macronbelowcomb"),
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
        add_features(font)


def add_below_mark(font, name, unicode, above_name):
    """Move a mark from above the x-height to as far below the baseline as dotbelowcomb."""
    above = font[above_name]
    slant = math.tan(math.radians(-(font.info.italicAngle or 0)))
    # Follow the italic slant, so the mark keeps its place on the letter's axis.
    dy = font["dotbelowcomb"].getBounds(font).yMax - above.getBounds(font).yMax
    glyph = new_glyph(font, name, [unicode], "mark")
    above.drawPoints(TransformPointPen(glyph.getPointPen(), (1, 0, 0, 1, dy * slant, dy)))
    attach = anchor(above, "_top")
    x = attach.x - attach.y * slant
    y = glyph.getBounds(font).yMin
    glyph.appendAnchor({"name": "_bottom", "x": round(x), "y": 0})
    glyph.appendAnchor({"name": "bottom", "x": round(x + y * slant), "y": y})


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
    for members in font.groups.values():
        if base_name in members:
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


def component(name, dx):
    return Component(name, (1, 0, 0, 1, dx, 0))


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)
