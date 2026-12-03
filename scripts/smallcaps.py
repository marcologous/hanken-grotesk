"""Add Latin small caps, with the smcp and c2sc features and their kerning.

A small cap is a capital from a heavier weight, scaled to a little above the
x-height: the weight whose stems, once scaled, match the lowercase stems. For the black
master, that weight lies beyond the black master, so its small caps are
extrapolated. Interpolation and uniform scaling both preserve the italic
slant.

Accented small caps attach lowercase marks to the small cap's anchors.
Components placed by hand, like the stroke in Ł, are scaled with the outline.
"""

import unicodedata

import numpy as np
from fontTools.misc.transform import Identity, Transform
from glyphsLib.glyphdata import get_glyph

from extend import FIGURES, component, new_glyph, replace_once

SUFFIX = ".sc"
# Small caps' height and spacing, relative to the lowercase. Small caps as
# tall as the x-height look like petite caps; fonts with designed small caps
# and x-heights like this one's make them 1.07 to 1.11 times as tall.
SIZE = 1.08


def add_small_caps(designspace):
    sources = sorted(designspace.sources, key=lambda s: next(iter(s.location.values())))
    weights = [next(iter(s.location.values())) for s in sources]
    fonts = [s.font for s in sources]
    scale = SIZE * fonts[0].info.xHeight / fonts[0].info.capHeight
    # Figures, tabular and proportional, are as tall as capitals, so all
    # small caps get small-cap figures too.
    capitals = latin_capitals(fonts[0]) + [
        n for n in fonts[0].lib["public.glyphOrder"]
        if n.split(".")[0] in FIGURES and n.partition(".")[2] in ("", "lf")]
    plans = {name: plan(fonts, name, capitals) for name in capitals}
    print("Small caps with outlined components:",
          [name for name, p in plans.items() if ("outline",) in p])

    # The weight whose capital stems, scaled, match each master's lowercase.
    cap_stems = [stem(f, "H") for f in fonts]
    sc_weights = [inverse(weights, cap_stems, stem(f, "n") / scale) for f in fonts]
    print("Small caps from weights", [round(w) for w in sc_weights], "for masters", weights)
    h_lsbs = [f["H"].getBounds(f).xMin for f in fonts]

    for font, weight, w in zip(fonts, weights, sc_weights):
        # Extra space on each side, so that H's sidebearings are n's, scaled
        # like the small caps.
        pad = SIZE * font["n"].getBounds(font).xMin - scale * interpolate(weights, h_lsbs, w)

        def at_weight(values, at=w):
            return interpolate(weights, values, at)

        def place(xy):
            return round(scale * xy[0] + pad), round(scale * xy[1])

        def build(name):
            if name + SUFFIX in font:
                return font[name + SUFFIX]
            glyph = new_glyph(font, name + SUFFIX, [], "base")
            outlines = [outline(f, f[name], components=False) for f in fonts]
            # Extrapolating past the black master closes small counters, like
            # the 4's, so such glyphs come from a lighter weight.
            at = next(x for x in np.linspace(w, weight, 9) if all(
                a / b > 0.2 for a, b in zip(areas(at_weight_outline(outlines, x)),
                                            areas(outline(font, font[name], components=False)))))
            glyph.width = round(scale * at_weight([f[name].width for f in fonts], at) + 2 * pad)
            draw(glyph, at_weight_outline(outlines, at), place)
            anchors = {a.name: place(xy) for a, xy in zip(
                font[name].anchors,
                at_weight([[(a.x, a.y) for a in f[name].anchors] for f in fonts], at))}
            if plans[name]:
                anchors, placed, letters = {}, [], 0
                for i, (kind, *how) in enumerate(plans[name]):
                    base = font[name].components[i].baseGlyph
                    if kind == "letter":
                        dx, dy = at_weight(
                            [f[name].components[i].transformation[4:] for f in fonts], at)
                        # Every letter before this one gained a pad on each side.
                        dx, dy = round(scale * dx + 2 * pad * letters), round(scale * dy)
                        letters += 1
                        part = build(base)
                    elif kind == "mark":
                        j, attach = how
                        part = font[base.removesuffix(".case")]
                        ((mx, my),) = [(a.x, a.y) for a in part.anchors if a.name == "_" + attach]
                        dx, dy = placed[j][attach][0] - mx, placed[j][attach][1] - my
                    else:
                        draw(glyph, at_weight_outline([
                            outline(f, f[base], f[name].components[i].transformation)
                            for f in fonts], at), place)
                        placed.append({})
                        continue
                    glyph.components.append(component(part.name, dx, dy))
                    placed.append({a.name: (a.x + dx, a.y + dy) for a in part.anchors})
                    anchors |= {k: v for k, v in placed[-1].items() if not k.startswith("_")}
            for anchor_name, (x, y) in anchors.items():
                glyph.appendAnchor({"name": anchor_name, "x": x, "y": y})
            return glyph

        def at_weight_outline(outlines, at=w):
            coords = at_weight([[(x, y) for x, y, _ in o] for o in outlines], at)
            return [(x, y, t) for (x, y), (_, _, t) in zip(coords, outlines[0])]

        for name in capitals:
            build(name)
        add_kerning(font, scale, capitals)
        add_features(font, capitals)


def latin_capitals(font):
    """The Latin capitals in the font's @Uppercase class, which includes their variants."""
    text = font.features.text
    start = text.index("@Uppercase = [") + len("@Uppercase = [")
    names = text[start:text.index("]", start)].split()
    return [n for n in names if "_" not in n and get_glyph(n.split(".")[0]).script == "latin"]


def plan(fonts, name, capitals):
    """How to make each component's small cap, the same way in every master.

    A mark hangs on an anchor if it does in any master: some masters nudge
    capital marks off their anchors, and the lowercase marks replacing them
    go back on.
    """
    plans = [[how(f, f[name], i, capitals) for i in range(len(f[name].components))]
             for f in fonts]
    choices = [set(p) - {("outline",)} or {("outline",)} for p in zip(*plans)]
    assert all(len(c) == 1 for c in choices), (name, plans)
    return [c.pop() for c in choices]


def how(font, glyph, i, capitals):
    c = glyph.components[i]
    if tuple(c.transformation[:4]) != (1, 0, 0, 1):  # Like six, a turned nine
        return ("outline",)
    if c.baseGlyph in capitals:
        return ("letter",)
    if font.lib["public.openTypeCategories"].get(c.baseGlyph) == "mark":
        # The anchor the mark hangs on, on the latest component that has it.
        for j in reversed(range(i)):
            prior = glyph.components[j]
            for a in font[c.baseGlyph].anchors:
                for b in font[prior.baseGlyph].anchors:
                    if ("_" + b.name == a.name
                            and abs(a.x + c.transformation[4] - b.x - prior.transformation[4]) < 1
                            and abs(a.y + c.transformation[5] - b.y - prior.transformation[5]) < 1):
                        return ("mark", j, b.name)
    return ("outline",)


def outline(font, glyph, transformation=Identity, components=True):
    """A glyph's points as (x, y, type), each contour followed by an "end" entry."""
    t = Transform(*transformation)
    points = []
    for contour in glyph.contours:
        points += [(*t.transformPoint((p.x, p.y)), p.type) for p in contour] + [(0, 0, "end")]
    for c in glyph.components if components else []:
        points += outline(font, font[c.baseGlyph], t.transform(c.transformation))
    return points


def draw(glyph, points, place):
    pen = glyph.getPointPen()
    contour = []
    for x, y, type in points:
        if type != "end":
            contour.append((place((x, y)), type))
            continue
        pen.beginPath()
        for xy, segment_type in contour:
            pen.addPoint(xy, segment_type)
        pen.endPath()
        contour = []


def areas(points):
    """The signed area of each contour in an outline, counting control points as corners."""
    result, contour = [], []
    for x, y, type in points:
        if type != "end":
            contour.append((x, y))
            continue
        result.append(sum(x0 * y1 - x1 * y0
                          for (x0, y0), (x1, y1) in zip(contour, contour[1:] + contour[:1])) / 2)
        contour = []
    return result


def stem(font, name, height=150):
    """The width of a glyph's first stem, along a horizontal line near its foot."""
    xs = []
    for contour in font[name].contours:
        for p, q in zip(contour, contour.points[1:] + contour.points[:1]):
            if q.type == "line" and (p.y - height) * (q.y - height) < 0:
                xs.append(p.x + (height - p.y) * (q.x - p.x) / (q.y - p.y))
    xs.sort()
    return xs[1] - xs[0]


def interpolate(weights, values, w):
    """Interpolate values linearly between masters, extrapolating past the ends."""
    values = np.asarray(values, dtype=float)
    i = min(max(np.searchsorted(weights, w) - 1, 0), len(weights) - 2)
    return values[i] + (w - weights[i]) / (weights[i + 1] - weights[i]) * (values[i + 1] - values[i])


def inverse(weights, values, target):
    """The weight at which increasing values interpolate to target."""
    i = min(max(np.searchsorted(values, target) - 1, 0), len(values) - 2)
    return weights[i] + (target - values[i]) / (values[i + 1] - values[i]) * (weights[i + 1] - weights[i])


def add_kerning(font, scale, capitals):
    """Kern small caps like their capitals, scaled, and next to capitals, as in McD."""
    capitals = set(capitals)
    for group, members in list(font.groups.items()):
        if small := [m + SUFFIX for m in members if m in capitals]:
            font.groups[group + SUFFIX] = small

    def is_capital(side):
        return side in capitals or side + SUFFIX in font.groups

    pairs = {}
    for (left, right), value in font.kerning.items():
        value = round(value * scale)
        if is_capital(left) or is_capital(right):
            pairs[(left + SUFFIX if is_capital(left) else left,
                   right + SUFFIX if is_capital(right) else right)] = value
        if is_capital(left) and is_capital(right):
            pairs[(left, right + SUFFIX)] = pairs[(left + SUFFIX, right)] = value
    font.kerning.update(pairs)


def add_features(font, capitals):
    """Add smcp and c2sc for Latin only, so browsers still synthesize Greek small caps.

    Only c2sc changes figures, as all-small-caps text does in CSS.
    """
    capitals = set(capitals)
    cmap = {u: g.name for g in font for u in g.unicodes}

    def small(name):
        return name + SUFFIX if name in capitals else name

    smcp = {"idotaccent": ["Idotaccent.sc"], "jdotless": ["J.sc"], "kgreenlandic": ["K.sc"]}
    for u, name in sorted(cmap.items()):
        upper = chr(u).upper()
        if (unicodedata.category(chr(u)) != "Ll" or "LATIN" not in unicodedata.name(chr(u))
                or name in smcp or upper == chr(u)):  # Some, like ʕ, have no capital.
            continue
        if any(ord(c) not in cmap for c in upper):
            assert name == "florin", name  # Ƒ isn't in the font.
            continue
        smcp[name] = [small(cmap[ord(c)]) for c in upper]
    # Variants: the capital's variant if there is one, else the plain capital.
    for name in font.lib["public.glyphOrder"]:
        base, *suffixes = name.split(".")
        if suffixes and base in smcp and len(smcp[base]) == 1 and not name.endswith(SUFFIX):
            capital = smcp[base][0].removesuffix(SUFFIX)
            smcp[name] = [next(c + SUFFIX for c in [
                ".".join([capital, *suffixes[k:]]) for k in range(len(suffixes))] + [capital]
                if c in capitals)]

    case_marks = sorted(n for n in font.keys() if n.endswith(".case")
                        and font.lib["public.openTypeCategories"].get(n) == "mark")
    marks = [n.removesuffix(".case") for n in case_marks]
    languages = [line.split()[2].rstrip(";") for line in font.features.text.splitlines()
                 if line.startswith("languagesystem latn ")]
    languages = "".join(f"    language {lang};\n" for lang in languages if lang != "dflt")

    def lookup(name, rules):
        return f"    lookup {name} {{\n" + "".join(f"        {r};\n" for r in rules) + f"    }} {name};\n"

    smcp_features = "feature smcp {\n    script latn;\n" + lookup("smcp_single", [
        f"sub {k} by {v[0]}" for k, v in smcp.items() if len(v) == 1
    ]) + lookup("smcp_multiple", [
        f"sub {k} by {' '.join(v)}" for k, v in smcp.items() if len(v) > 1
    ]) + languages + "} smcp;\n\n"
    # Marks after capitals become their case forms in ccmp; after small caps,
    # they go back.
    c2sc_features = "feature c2sc {\n    script latn;\n" + lookup("c2sc_single", [
        f"sub {n} by {n}{SUFFIX}" for n in sorted(capitals)
    ]) + lookup("c2sc_marks", [
        f"sub [{' '.join(sorted(n + SUFFIX for n in capitals))} {' '.join(marks)}] "
        f"[{' '.join(case_marks)}]' by [{' '.join(marks)}]"
    ]) + languages + "} c2sc;\n\n"
    ss03 = "".join(f"sub {n.removesuffix('.ss03')}{SUFFIX} by {n}{SUFFIX};\n"
                   for n in sorted(capitals) if n.endswith(".ss03"))

    text = font.features.text
    text = replace_once(text, "feature dlig {", smcp_features + c2sc_features + "feature dlig {")
    text = replace_once(text, "\n} ss03;", "\n" + ss03 + "} ss03;")
    font.features.text = text
