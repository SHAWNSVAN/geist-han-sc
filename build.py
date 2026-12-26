#!/usr/bin/env python3
"""Build geist han sc: Source Han Sans SC base with Geist Sans Latin glyphs."""

from pathlib import Path

from fontTools import subset
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
VENDOR_DIR = ROOT / "vendor"
OUT_DIR = ROOT / "dist"

FAMILY = "geist han sc"
WEIGHTS = [
    ("ExtraLight", "ExtraLight"),
    ("Light", "Light"),
    ("Normal", "Regular"),
    ("Regular", "Regular"),
    ("Medium", "Medium"),
    ("Bold", "Bold"),
    ("Heavy", "Black"),
]

COPYRIGHT = (
    "Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font "
    "Name 'Source'. Copyright 2024 The Geist Project Authors "
    "(https://github.com/vercel/geist-font)."
)
LICENSE = (
    'This Font Software is licensed under the SIL Open Font License, '
    'Version 1.1. This Font Software is distributed on an "AS IS" BASIS, '
    "WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. "
    "See the SIL Open Font License for the specific language, permissions and "
    "limitations governing your use of this Font Software."
)


def subset_source(font: TTFont) -> None:
    cmap = font.getBestCmap()
    options = subset.Options()
    options.layout_features = ["*"]
    options.notdef_outline = True
    options.name_IDs = ["*"]
    options.name_legacy = True
    options.name_languages = ["*"]
    options.recalc_timestamp = False
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=list(cmap.keys()))
    subsetter.subset(font)
    if font.getBestCmap() != cmap:
        raise SystemExit("Subsetting changed cmap codepoint->glyph mapping")
    if len(font.getGlyphOrder()) > 65535:
        raise SystemExit("Subsetting left too many glyphs")


def draw_geist_glyph(font: TTFont, geist_font: TTFont, geist_name: str):
    adv, lsb = geist_font["hmtx"][geist_name]
    glyphset = font.getGlyphSet()
    pen = T2CharStringPen(adv, glyphset)
    geist_font.getGlyphSet()[geist_name].draw(pen)
    return pen, adv, lsb


def make_charstring(font: TTFont, fd: int, pen):
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    private = top.FDArray[fd].Private
    return pen.getCharString(private=private, globalSubrs=cff.GlobalSubrs)


def replace_glyph(font: TTFont, glyph_name: str, geist_font: TTFont, geist_name: str) -> None:
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    fd = top.FDSelect[font.getGlyphID(glyph_name)]
    pen, adv, lsb = draw_geist_glyph(font, geist_font, geist_name)
    cstr = make_charstring(font, fd, pen)
    charstrings = top.CharStrings
    index = charstrings.charStrings[glyph_name]
    charstrings.charStringsIndex[index] = cstr
    font["hmtx"][glyph_name] = (adv, lsb)


def add_glyph(
    font: TTFont,
    base_glyph: str,
    geist_font: TTFont,
    geist_name: str,
    free_cids: list[str],
) -> str:
    if not free_cids:
        raise SystemExit("No free CID slots left for split glyphs")
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    fd = top.FDSelect[font.getGlyphID(base_glyph)]
    pen, adv, lsb = draw_geist_glyph(font, geist_font, geist_name)
    cstr = make_charstring(font, fd, pen)

    name = free_cids.pop(0)
    order = list(font.getGlyphOrder())
    order.append(name)
    font.setGlyphOrder(order)
    top.charset.append(name)
    top.FDSelect.append(fd)

    charstrings = top.CharStrings
    charstrings.charStringsIndex.append(cstr)
    charstrings.charStrings[name] = len(charstrings.charStringsIndex) - 1

    font["hmtx"][name] = (adv, lsb)
    vmtx = font["vmtx"][base_glyph] if "vmtx" in font else None
    font["vmtx"][name] = vmtx if vmtx is not None else (0, 0)
    return name


def set_cmap_glyph(font: TTFont, cp: int, glyph_name: str) -> None:
    for table in font["cmap"].tables:
        if table.isUnicode() and cp in table.cmap:
            table.cmap[cp] = glyph_name


def replace_latin_glyphs(font: TTFont, geist_font: TTFont) -> tuple[int, int]:
    sh_cmap = font.getBestCmap()
    geist_cmap = geist_font.getBestCmap()
    intersection = sorted(set(sh_cmap) & set(geist_cmap))
    inter_set = set(intersection)

    all_cps_by_glyph: dict[str, list[int]] = {}
    for cp, glyph_name in sh_cmap.items():
        all_cps_by_glyph.setdefault(glyph_name, []).append(cp)
    target_cps_by_glyph: dict[str, list[int]] = {}
    for cp in intersection:
        target_cps_by_glyph.setdefault(sh_cmap[cp], []).append(cp)

    used = {name for name in font.getGlyphOrder() if name.startswith("cid")}
    free_cids = [
        f"cid{n:05d}" for n in range(1, 65535) if f"cid{n:05d}" not in used
    ]
    if not free_cids:
        raise SystemExit("No free CID slots available after subsetting")

    split_count = 0
    for glyph_name in sorted(target_cps_by_glyph):
        target_cps = target_cps_by_glyph[glyph_name]
        has_nontarget = any(
            cp not in inter_set for cp in all_cps_by_glyph[glyph_name]
        )
        groups: dict[str, list[int]] = {}
        for cp in target_cps:
            groups.setdefault(geist_cmap[cp], []).append(cp)
        ordered_groups = sorted(groups.items(), key=lambda item: min(item[1]))
        for group_index, (geist_name, cps) in enumerate(ordered_groups):
            if not has_nontarget and group_index == 0:
                replace_glyph(font, glyph_name, geist_font, geist_name)
                continue
            new_name = add_glyph(
                font, glyph_name, geist_font, geist_name, free_cids
            )
            split_count += 1
            for cp in cps:
                set_cmap_glyph(font, cp, new_name)

    order = list(font.getGlyphOrder())
    if len(order) > 65535:
        raise SystemExit(f"Glyph count {len(order)} exceeds 65535")
    font["maxp"].numGlyphs = len(order)
    font.getReverseGlyphMap(rebuild=True)
    return len(intersection), split_count


def set_names(font: TTFont, style: str) -> None:
    names = font["name"]
    names.names = [n for n in names.names if n.nameID in {13, 14}]
    ps_name = f"GeistHanSC-{style}"
    if style in ("Regular", "Bold"):
        legacy_family = FAMILY
        legacy_style = style
        full_name = FAMILY if style == "Regular" else f"{FAMILY} Bold"
    else:
        legacy_family = f"{FAMILY} {style}"
        legacy_style = "Regular"
        full_name = legacy_family
    values = {
        0: COPYRIGHT,
        1: legacy_family,
        2: legacy_style,
        3: f"{FAMILY} {style} 2.004",
        4: full_name,
        5: "Version 2.004; geist-han-sc",
        6: ps_name,
        13: LICENSE,
        14: "https://openfontlicense.org",
        16: FAMILY,
        17: style,
    }
    for name_id, value in values.items():
        names.setName(value, name_id, 3, 1, 0x409)
        names.setName(value, name_id, 1, 0, 0)
    cff = font["CFF "].cff
    cff.fontNames[0] = ps_name
    top = cff.topDictIndex[0]
    top.FamilyName = FAMILY
    top.FullName = full_name
    top.Weight = style


def build_weight(style: str, geist_style: str) -> None:
    source = VENDOR_DIR / f"SourceHanSansSC-{style}.otf"
    geist_source = VENDOR_DIR / f"Geist-{geist_style}.otf"
    if not source.exists() or not geist_source.exists():
        raise SystemExit(
            f"Missing vendor sources for {style}; run ./scripts/fetch-sources.sh first"
        )
    out_font = OUT_DIR / f"GeistHanSC-{style}.otf"
    font = TTFont(source, recalcTimestamp=False)
    geist_font = TTFont(geist_source, recalcTimestamp=False)
    expected_weight = font["OS/2"].usWeightClass
    subset_source(font)
    intersection, split_count = replace_latin_glyphs(font, geist_font)
    set_names(font, style)
    if font["OS/2"].usWeightClass != expected_weight:
        raise SystemExit("OS/2 weight class changed")
    font.save(out_font)
    print(
        f"Wrote {out_font} ({intersection} replaced codepoints, "
        f"{split_count} split glyphs, {font['maxp'].numGlyphs} glyphs, "
        f"OS/2 weight {font['OS/2'].usWeightClass})"
    )


def main() -> None:
    import sys

    OUT_DIR.mkdir(exist_ok=True)
    requested = sys.argv[1:] or [style for style, _ in WEIGHTS]
    by_style = dict(WEIGHTS)
    for style in requested:
        if style not in by_style:
            raise SystemExit(f"unknown weight: {style}")
        build_weight(style, by_style[style])


if __name__ == "__main__":
    main()
