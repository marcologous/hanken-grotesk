# Hanken Grotesk KP

This fork builds Hanken Grotesk KP, which adds the following to Hanken Grotesk:

- **Small caps:** `smcp` and `c2sc` for Latin, in every weight, upright and italic. Small caps are 1.08 times as tall as the x-height, and each is drawn from a heavier capital, so its stems match the lowercase.
- **Transliteration letters:** ʾ ʿ ʹ ʺ ʔ ʕ ʼ ʻ, the letters with dots, lines, and breves below (Ḥ ṣ ḏ ẖ Ḫ …), and the combining macron and breve below (U+0331, U+032E).
- **Figures:** small-cap figures in `c2sc`, tabular and proportional, and superior and inferior figures for every digit, with `sups`, `subs`, and `sinf` and the Unicode superscripts and subscripts (⁰–⁹, ₀–₉).
- **Spaces and symbols:** thin, hair, and narrow no-break spaces (1/5, 1/10, and 1/5 em), the word joiner, the primes ′ ″, and the midline ellipsis ⋯ on the math axis.
- **WOFF2:** `dist/variable/` has each variable font as WOFF2 too, with every glyph and feature.

![Hanken Grotesk with Chrome's synthesized small caps, above Hanken Grotesk KP, at weights 100, 400, 700, and 900, upright and italic](images/kp-proof.png)

![Superscripts, subscripts, and small-cap figures in Chrome, before and after](images/kp-figures.png)

![Primes, the midline ellipsis, and narrow no-break, thin, and hair spaces in Chrome, before and after](images/kp-spaces.png)

To build the variable fonts into `dist/variable/`, [install uv](https://docs.astral.sh/uv/), then run:

```sh
uv run build.py
```

`uv run build.py --pristine` builds upstream's fonts with the same pipeline, into `build/fonts/`, and `uv run scripts/compare.py OLD.ttf NEW.ttf` checks that two builds render alike. CI checks that the committed fonts in `dist/` match a fresh build, and `scripts/coverage.py` checks that they map every character the fork adds.

To use the fonts from a JavaScript project, depend on a release tag:

```sh
pnpm add github:kpozin/hanken-grotesk#v1.1.1
```

The upstream README follows.

# Hanken Grotesk

## 1. Typeface Overview

Hanken Grotesk is a sans serif typeface inspired by the classic grotesques. Geometry, metrics, punctuations and OpenType features have been updated to support a wide range of projects such as environmental signage, textface for books and magazines, Interface, Websites and Mobile Applications.

The Hanken Grotesk project is led by Alfredo Marco Pradil.

To contribute, see github.com/marcologous/hanken-grotesk

---

## 2. Font Family

| Style | Weight | Width | Optical Sizing |
|-------|--------|-------|----------------|
| Light | 300 | Normal | Yes |
| Regular | 400 | Normal | Yes |
| Medium | 500 | Normal | Yes |
| SemiBold | 600 | Normal | Yes |
| Bold | 700 | Normal | Yes |
| Black | 900 | Normal | Yes |

### Variable Font

```
fonts/variable/HankenGrotesk-VF.ttf
```

The variable font implements weight axis (`wght`) for granular weight control between 300–900.

---

## 3. Technical Specifications

### Supported Formats

- **OpenType (OTF)** — `fonts/otf/`
- **TrueType (TTF)** — `fonts/ttf/`
- **Variable (TTF/VF)** — `fonts/variable/`
- **Web Open Font Format 2 (WOFF2)** — `fonts/web/`

### Character Set

- **Latin Basic** — U+0020–U+007F
- **Latin Extended-A** — U+0100–U+017F
- **Latin Extended-B** — U+0180–U+024F
- **Greek and Coptic** — U+0370–U+03FF
- **Greek Core
- **Cyrillic** — U+0400–U+04FF *(pending — see [#2](https://github.com/marcologous/hanken-grotesk/issues/2))*
- **Currency Symbols** — U+20A0–U+20CF
- **Mathematical Operators** — U+2200–U+22FF

### OpenType Features

| Feature | Tag | Description |
|---------|-----|-------------|
| Small Caps | `smcp` | Lowercase as small capitals |
| Case-Sensitive Forms | `case` | Adjusts punctuation for capitals |
| Tabular Figures | `tnum` | Monospaced numerals |
| Lining Figures | `lnum` | Uppercase-height numerals |
| Oldstyle Figures | `onum` | Text-height numerals |
| Fractions | `frac` | Diagonal fractions |
| Ordinals | `ordn` | Ordinal forms (1st, 2nd, 3rd) |
| Superscript | `sups` | Superscript characters |
| Subscript | `subs` | Subscript characters |
| slashed-zero | `zero` | Slashed zero variant |
| kern | `kern` | Kerning pairs |

---

## 4. Build Pipeline

### Prerequisites

- Python 3.8+
- fontmake
- gftools
- fonttools

### Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Build Commands

```bash
# Build static fonts
cd sources
gftools builder config.yml

# Build variable font
gftools builder config.yml --variable
```

### CI/CD

Automated builds run on every push to `master`. View workflow logs:

```
.github/workflows/build.yml
```

---

## 5. Project Structure

```
hanken-grotesk/
├── .github/
│   └── workflows/
│       └── build.yml
├── documentation/
│   └── SPECimen.md
├── fonts/
│   ├── otf/              # OpenType static
│   ├── ttf/              # TrueType static
│   ├── variable/        # Variable font
│   └── web/             # WOFF2 web fonts
├── images/
├── sources/              # Glyphs source files
├── AUTHORS.txt
├── CONTRIBUTORS.txt
├── OFL.txt
├── README.md
└── requirements.txt
```

---

## 6. Contributing

Contributions are welcome. Please review the [contribution guidelines](CONTRIBUTORS.txt) before submitting enhancements or bug fixes.

### Reporting Issues

For technical issues (missing glyphs, rendering bugs, build failures), please [open an issue](https://github.com/marcologous/hanken-grotesk/issues).

### Font Testing

Test files are available in `fonts/`. For web testing, use the WOFF2 files in `fonts/web/`.

---

## 7. License

Hanken Grotesk is distributed under the **SIL Open Font License 1.1**.

See [OFL.txt](OFL.txt) for full license text.

---

## 8. Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.001 | 2024-01 | Initial release with 6 weights, variable font support |
| 1.x | 2023 | Development phase |

---
