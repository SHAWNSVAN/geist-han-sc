#!/usr/bin/env python3
"""Verify all merged geist han sc weights against Source Han Sans SC and Geist."""

from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
VENDOR_DIR = ROOT / "vendor"
DIST_DIR = ROOT / "dist"

FAMILY = "geist han sc"
WEIGHTS = [
    ("ExtraLight", "ExtraLight", 250),
    ("Light", "Light", 300),
    ("Normal", "Regular", 350),
    ("Regular", "Regular", 400),
    ("Medium", "Medium", 500),
    ("Bold", "Bold", 700),
    ("Heavy", "Black", 900),
]
INTERSECTION_SIZE = 475
LATIN_TEXT = "The quick brown fox jumps over 13 lazy dogs. !@#$%^&*()-_=+[]{};:'\",.<>/?\\|~"
GREEK_CYRILLIC_TEXT = "Ελληνικά Кириллица"
CJK_TEXT = "思源黑体简体中文测试，你好世界。"


def outline(font: TTFont, glyphset, glyph_name: str):
    pen = RecordingPen()
    glyphset[glyph_name].draw(pen)
    return pen.value


def check_cff_structure(font: TTFont, label: str) -> None:
    assert "CFF " in font, f"{label}: missing CFF table"
    assert "CFF2" not in font, f"{label}: unexpected CFF2 table"
    assert "glyf" not in font, f"{label}: unexpected glyf table"
    top = font["CFF "].cff.topDictIndex[0]
    assert getattr(top, "ROS", None) == ("Adobe", "Identity", 0), f"{label}: not CID-keyed CFF"
    assert hasattr(top, "FDArray") and hasattr(top, "FDSelect"), f"{label}: missing CFF FD data"
    count = font["maxp"].numGlyphs
    order = font.getGlyphOrder()
    assert count <= 65535, f"{label}: glyph count {count} exceeds 65535"
    assert len(order) == count, f"{label}: glyph order/maxp mismatch"
    assert len(top.charset) == count, f"{label}: charset length mismatch"
    assert len(top.FDSelect) == count, f"{label}: FDSelect length mismatch"
    charstrings = top.CharStrings
    assert len(charstrings.charStringsIndex) == count, f"{label}: charstring count mismatch"
    for name in order:
        assert name == ".notdef" or (
            name.startswith("cid") and len(name) == 8 and name[3:].isdigit()
        ), f"{label}: invalid CID glyph name {name!r}"
        assert name in charstrings.charStrings, f"{label}: missing charstring for {name}"
        assert name in font["hmtx"].metrics, f"{label}: missing hmtx for {name}"
        if "vmtx" in font:
            assert name in font["vmtx"].metrics, f"{label}: missing vmtx for {name}"
    for name in order:
        cs = charstrings.charStringsIndex[charstrings.charStrings[name]]
        cs.decompile()
        assert cs.program, f"{label}: empty charstring for {name}"


def check_names(font: TTFont, style: str, weight: int) -> None:
    names = font["name"]
    ps_name = f"GeistHanSC-{style}"
    assert font["OS/2"].usWeightClass == weight, (
        f"{style}: OS/2 weight {font['OS/2'].usWeightClass} != {weight}"
    )
    if style in ("Regular", "Bold"):
        legacy_family = FAMILY
        legacy_style = style
        full_name = FAMILY if style == "Regular" else f"{FAMILY} Bold"
    else:
        legacy_family = f"{FAMILY} {style}"
        legacy_style = "Regular"
        full_name = legacy_family
    expected = {
        1: legacy_family,
        2: legacy_style,
        4: full_name,
        6: ps_name,
        16: FAMILY,
        17: style,
    }
    for name_id, value in expected.items():
        actual = names.getDebugName(name_id)
        assert actual == value, f"{style}: nameID {name_id} {actual!r} != {value!r}"
    copyright_text = names.getDebugName(0) or ""
    assert "Adobe" in copyright_text and "Source" in copyright_text, (
        f"{style}: copyright missing Source Han notice"
    )
    assert "Geist" in copyright_text, f"{style}: copyright missing Geist notice"
    license_text = names.getDebugName(13) or ""
    assert "SIL Open Font License" in license_text, f"{style}: missing OFL notice"
    official = names.getDebugName(14) or ""
    assert "openfontlicense" in official, f"{style}: missing OFL URL"
    top = font["CFF "].cff.topDictIndex[0]
    assert font["CFF "].cff.fontNames[0] == ps_name, f"{style}: CFF font name mismatch"
    assert top.FamilyName == FAMILY, f"{style}: CFF FamilyName mismatch"
    assert top.FullName == full_name, f"{style}: CFF FullName mismatch"
    assert top.Weight == style, f"{style}: CFF Weight mismatch"


def check_features(source: TTFont, output: TTFont, style: str) -> None:
    for tag in ("GSUB", "GPOS"):
        src_tags = {
            rec.FeatureTag
            for rec in source[tag].table.FeatureList.FeatureRecord
        }
        out_tags = {
            rec.FeatureTag
            for rec in output[tag].table.FeatureList.FeatureRecord
        }
        assert src_tags == out_tags, f"{style}: {tag} feature tags changed"
    assert "COLR" not in output and "CPAL" not in output, (
        f"{style}: unexpected COLR/CPAL table"
    )


def check_shaping(path: Path, style: str) -> None:
    blob = hb.Blob.from_file_path(str(path))
    face = hb.Face(blob)
    font = hb.Font(face)
    for label, text in (
        ("Latin", LATIN_TEXT),
        ("Greek/Cyrillic", GREEK_CYRILLIC_TEXT),
        ("CJK", CJK_TEXT),
    ):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        infos = buf.glyph_infos
        assert infos, f"{style}: no shaping output for {label}"
        for info in infos:
            assert info.codepoint != 0, f"{style}: .notdef in {label} shaping"
        positions = buf.glyph_positions
        assert len(positions) == len(infos), f"{style}: shaping position count mismatch"
        if label in ("Latin", "CJK") and len(infos) != len(text):
            raise AssertionError(
                f"{style}: {label} shaping produced {len(infos)} glyphs for {len(text)} chars"
            )


def verify_weight(style: str, geist_style: str, weight: int) -> tuple[int, int, int]:
    source_path = VENDOR_DIR / f"SourceHanSansSC-{style}.otf"
    geist_path = VENDOR_DIR / f"Geist-{geist_style}.otf"
    output_path = DIST_DIR / f"GeistHanSC-{style}.otf"
    assert source_path.exists(), f"{style}: missing {source_path}"
    assert geist_path.exists(), f"{style}: missing {geist_path}"
    assert output_path.exists(), f"{style}: missing {output_path}"

    source = TTFont(source_path, recalcTimestamp=False)
    geist = TTFont(geist_path, recalcTimestamp=False)
    output = TTFont(output_path, recalcTimestamp=False)

    check_cff_structure(output, style)
    check_names(output, style, weight)
    check_features(source, output, style)

    source_cmap = source.getBestCmap()
    geist_cmap = geist.getBestCmap()
    output_cmap = output.getBestCmap()
    assert set(output_cmap) == set(source_cmap), f"{style}: output cmap codepoint set differs"
    intersection = sorted(set(source_cmap) & set(geist_cmap))
    assert len(intersection) == INTERSECTION_SIZE, (
        f"{style}: intersection {len(intersection)} != {INTERSECTION_SIZE}"
    )
    inter_set = set(intersection)

    geist_glyphset = geist.getGlyphSet()
    output_glyphset = output.getGlyphSet()
    source_glyphset = source.getGlyphSet()

    geist_hmtx = {}
    geist_outline = {}
    output_hmtx = output["hmtx"].metrics
    source_hmtx = source["hmtx"].metrics

    for cp in intersection:
        out_glyph = output_cmap[cp]
        geist_glyph = geist_cmap[cp]
        assert output_hmtx[out_glyph] == geist["hmtx"][geist_glyph], (
            f"{style}: U+{cp:04X} hmtx {output_hmtx[out_glyph]} != "
            f"{geist['hmtx'][geist_glyph]}"
        )
        assert output_glyphset[out_glyph].width == geist_glyphset[geist_glyph].width, (
            f"{style}: U+{cp:04X} charstring width mismatch"
        )
        if geist_glyph not in geist_hmtx:
            geist_hmtx[geist_glyph] = geist["hmtx"][geist_glyph]
            geist_outline[geist_glyph] = outline(geist, geist_glyphset, geist_glyph)
        assert outline(output, output_glyphset, out_glyph) == geist_outline[geist_glyph], (
            f"{style}: U+{cp:04X} outline differs from Geist {geist_glyph}"
        )

    out_middle = output_cmap[0x00B7]
    out_bullet = output_cmap[0x2022]
    assert out_middle != out_bullet, f"{style}: U+00B7/U+2022 still share a glyph"
    assert output_hmtx[out_middle][0] == geist["hmtx"][geist_cmap[0x00B7]][0], (
        f"{style}: U+00B7 width mismatch"
    )
    assert output_hmtx[out_bullet][0] == geist["hmtx"][geist_cmap[0x2022]][0], (
        f"{style}: U+2022 width mismatch"
    )
    if geist_style == "Regular":
        assert output_hmtx[out_middle][0] == 201, f"{style}: U+00B7 width != 201"
        assert output_hmtx[out_bullet][0] == 312, f"{style}: U+2022 width != 312"

    checked_nontarget: set[str] = set()
    for cp, src_glyph in source_cmap.items():
        if cp in inter_set:
            continue
        out_glyph = output_cmap[cp]
        assert out_glyph == src_glyph, (
            f"{style}: non-target U+{cp:04X} glyph {out_glyph} != {src_glyph}"
        )
        if src_glyph in checked_nontarget:
            continue
        checked_nontarget.add(src_glyph)
        assert output_hmtx[out_glyph] == source_hmtx[src_glyph], (
            f"{style}: non-target glyph {src_glyph} hmtx changed"
        )
        assert outline(output, output_glyphset, out_glyph) == outline(
            source, source_glyphset, src_glyph
        ), f"{style}: non-target glyph {src_glyph} outline changed"

    check_shaping(output_path, style)
    glyph_count = output["maxp"].numGlyphs
    print(
        f"PASS {style}: {glyph_count} glyphs, {len(intersection)} replaced, "
        f"{len(checked_nontarget)} non-target glyphs unchanged"
    )
    return glyph_count, len(intersection), len(checked_nontarget)


def main() -> None:
    expected_outputs = [DIST_DIR / f"GeistHanSC-{style}.otf" for style, _, _ in WEIGHTS]
    missing = [str(path) for path in expected_outputs if not path.exists()]
    assert not missing, f"missing outputs: {', '.join(missing)}"
    counts = []
    for style, geist_style, weight in WEIGHTS:
        counts.append((style, verify_weight(style, geist_style, weight)))
    print("verify: all 7 weights passed")
    print("glyph counts: " + ", ".join(f"{style}={data[0]}" for style, data in counts))


if __name__ == "__main__":
    main()
