"""Build Hanken Grotesk KP's variable fonts into dist/.

Usage: uv run build.py [--pristine]

Converts upstream's Glyphs sources to UFOs, adds this fork's glyphs and
features to them (see scripts/extend.py and scripts/smallcaps.py), and
builds the variable fonts with gftools. --pristine skips the additions and
keeps upstream's family name, to check the pipeline against a build
straight from the sources.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import glyphsLib
import ufoLib2
import yaml
from fontTools.ttLib import woff2

sys.path.insert(0, str(Path(__file__).parent / "scripts"))
import extend  # noqa: E402
import smallcaps  # noqa: E402

ROOT = Path(__file__).parent
SOURCES = ["HankenGrotesk.glyphs", "HankenGrotesk-Italic.glyphs"]
FAMILY = "Hanken Grotesk KP"
BUILD = ROOT / "build"
# Fixes the fonts' creation and modification dates, so builds are
# byte-for-byte reproducible.
SOURCE_DATE_EPOCH = "1764633600"  # 2025-12-02


def main(pristine=False):
    output = BUILD / "fonts" if pristine else ROOT / "dist"
    for path in BUILD, output:
        shutil.rmtree(path, ignore_errors=True)
    config = yaml.safe_load((ROOT / "sources/config.yml").read_text())
    config |= {
        "sources": [],
        "outputDir": str(output),
        "buildStatic": False,
        "buildOTF": False,
        "buildWebfont": False,
        # Otherwise gftools builds a second family with smcp always on.
        "buildSmallCap": False,
    }
    for name in SOURCES:
        font = glyphsLib.load(ROOT / "sources" / name)
        if not pristine:
            font.familyName = FAMILY
        designspace = glyphsLib.to_designspace(
            font,
            ufo_module=ufoLib2,
            minimal=True,
            store_editor_state=False,
            write_skipexportglyphs=True,
        )
        # Each source is upright or italic, so drop the discrete ital axis
        # glyphsLib adds; with it, gftools tries to split each one in two.
        designspace.axes = [a for a in designspace.axes if a.tag != "ital"]
        for item in designspace.sources + designspace.instances:
            item.location.pop("Italic", None)
            item.designLocation.pop("Italic", None)
        if not pristine:
            extend.extend(designspace)
            smallcaps.add_small_caps(designspace)
        master_dir = BUILD / Path(name).stem
        master_dir.mkdir(parents=True)
        for source in designspace.sources:
            source.path = str(master_dir / source.filename)
            source.font.save(source.path, overwrite=True)
        path = master_dir / designspace.filename
        designspace.write(path)
        config["sources"].append(str(path))
    if not pristine:
        config["familyName"] = FAMILY
        config["stat"] = {
            filename.replace("HankenGrotesk", FAMILY.replace(" ", "")): axes
            for filename, axes in config["stat"].items()
        }
    config_path = BUILD / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False))
    subprocess.run(
        ["gftools", "builder", str(config_path)],
        check=True,
        env=os.environ | {"SOURCE_DATE_EPOCH": SOURCE_DATE_EPOCH},
    )
    if not pristine:
        for path in (output / "variable").glob("*.ttf"):
            woff2.compress(str(path), str(path.with_suffix(".woff2")))


if __name__ == "__main__":
    main(pristine="--pristine" in sys.argv[1:])
