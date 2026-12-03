"""Check that fonts map every character this fork adds.

Usage: uv run scripts/coverage.py FONT...
"""

import sys

from fontTools.ttLib import TTFont

ADDED = (
    "ʾʿʹʺʔʕʼʻ"  # Modifier letters and glottal stops
    "ɛɣˈ"  # IPA
    "ḌḍḤḥḲḳṢṣṬṭẒẓḆḇḎḏḴḵṮṯẖḪḫ̱̮"  # Letters and marks below
    "⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉"
    "   ⁠"  # Thin, hair, and narrow no-break spaces; word joiner
    "′″⋯"
)


def main(paths):
    ok = True
    for path in paths:
        cmap = TTFont(path).getBestCmap()
        if missing := [f"U+{ord(c):04X}" for c in ADDED if ord(c) not in cmap]:
            print(f"{path}: missing {' '.join(missing)}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
