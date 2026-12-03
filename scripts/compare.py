"""Compare two builds of a variable font by what they render.

Usage: uv run scripts/compare.py OLD.ttf NEW.ttf

For every character OLD maps, alone under each of OLD's GSUB features and
in pairs with a few common letters, at several weights, shape both fonts
with HarfBuzz, then compare the glyph positions and the glyphs rendered by
FreeType. Reports characters NEW drops and differences beyond the
tolerances below, and exits 1 if there are any.
"""

import sys
import unicodedata
from collections import defaultdict
from functools import cache

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

WEIGHTS = range(100, 901, 50)
PAIR_PARTNERS = "AHOVTnovy.,-1"
# Font units, of 1000 per em.
POSITION_TOLERANCE = 1
# Glyphs are rendered at 4 font units per pixel, and compared by the total
# difference in pixel coverage as a fraction of the glyph's ink. Upstream's
# fonts, exported from the Glyphs app, approximate cubic curves with fewer
# quadratics than fontmake does, which differs by up to 5% at weight 100.
PIXELS_PER_EM = 250
COVERAGE_TOLERANCE = 0.06


class Face:
    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        self.hb = hb.Font(hb.Face(hb.Blob(data)))
        self.ft = freetype.Face(path)
        self.ft.set_pixel_sizes(0, PIXELS_PER_EM)
        ttfont = TTFont(path)
        self.cmap = ttfont.getBestCmap()
        self.glyph_order = ttfont.getGlyphOrder()
        self.features = sorted(
            {r.FeatureTag for r in ttfont["GSUB"].table.FeatureList.FeatureRecord}
        )

    def set_weight(self, weight):
        self.hb.set_variations({"wght": weight})
        self.ft.set_var_design_coords([weight])
        self.render.cache_clear()

    def shape(self, text, features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, features)
        return [
            (info.codepoint, (pos.x_advance, pos.x_offset, pos.y_offset))
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions)
        ]

    @cache
    def render(self, gid):
        """Return the glyph's coverage bitmap, its left edge, and its top edge."""
        self.ft.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        slot = self.ft.glyph
        bitmap = slot.bitmap
        pixels = np.array(bitmap.buffer, dtype=float).reshape(bitmap.rows, bitmap.pitch)
        return pixels[:, : bitmap.width] / 255, slot.bitmap_left, slot.bitmap_top


def coverage_difference(a, b):
    """Return the difference between two renders as a fraction of a's ink."""
    (pa, la, ta), (pb, lb, tb) = a, b
    left, top = min(la, lb), max(ta, tb)
    width = max(la + pa.shape[1], lb + pb.shape[1]) - left
    height = top - min(ta - pa.shape[0], tb - pb.shape[0])
    canvas = np.zeros((2, height, width))
    for layer, (p, l, t) in zip(canvas, (a, b)):
        layer[top - t : top - t + p.shape[0], l - left : l - left + p.shape[1]] = p
    return np.abs(canvas[0] - canvas[1]).sum() / max(canvas[0].sum(), 1)


def compare_run(old, new, text, features):
    a, b = old.shape(text, features), new.shape(text, features)
    if len(a) != len(b):
        return f"{len(a)} glyphs -> {len(b)}"
    for (ga, pa), (gb, pb) in zip(a, b):
        if any(abs(x - y) > POSITION_TOLERANCE for x, y in zip(pa, pb)):
            return f"{old.glyph_order[ga]} position {pa} -> {pb}"
        if coverage_difference(old.render(ga), new.render(gb)) > COVERAGE_TOLERANCE:
            return f"{old.glyph_order[ga]} outline"
    return None


def main(old_path, new_path):
    old, new = Face(old_path), Face(new_path)
    dropped = sorted(set(old.cmap) - set(new.cmap))
    chars = [chr(c) for c in sorted(set(old.cmap) & set(new.cmap))]
    feature_sets = [{}] + [{tag: True} for tag in old.features]
    # Maps each problem to the weights it shows up at.
    problems = defaultdict(list)
    for weight in WEIGHTS:
        old.set_weight(weight)
        new.set_weight(weight)
        runs = [(text, features) for features in feature_sets for text in chars]
        if weight % 100 == 0:
            # ufo2ft doesn't kern Greek against Latin, though the Glyphs app does.
            latin = [c for c in chars if not unicodedata.name(c, "").startswith("GREEK")]
            runs += [(c + p, {}) for c in latin for p in PAIR_PARTNERS]
            runs += [(p + c, {}) for c in latin for p in PAIR_PARTNERS]
        for text, features in runs:
            if problem := compare_run(old, new, text, features):
                problems[f"{text!r} {list(features)}: {problem}"].append(weight)
    if dropped:
        print("Dropped:", " ".join(f"U+{c:04X}" for c in dropped))
    for problem, weights in problems.items():
        print(f"{problem} at wght {weights[0]}–{weights[-1]}")
    print(f"{len(problems)} difference(s) in {len(chars)} characters.")
    return 1 if problems or dropped else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
