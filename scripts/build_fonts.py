#!/usr/bin/env python3
"""
ElectionSymbol Variable & Static Font Builder
=============================================
Generates:
  1. Variable Font: ElectionSymbol-VF.ttf, ElectionSymbol-VF.woff2 (wght: 200-900)
  2. 8 Static Weight Fonts (TTF + WOFF2):
     - EL / ExtraLight (200)
     - L  / Light      (300)
     - N  / Normal     (350)
     - R  / Regular    (400)
     - M  / Medium     (500)
     - SB / SemiBold   (600)
     - B  / Bold       (700)
     - H  / Heavy      (900)
  3. Source Files:
     - UFO v3 master directories (ExtraLight, Regular, Heavy)
     - DesignSpace v5 document (ElectionSymbol.designspace)
     - SVG master vectors
     - Interactive HTML specimen (specimen.html)

Dependencies: fontTools, brotli
"""

import os
import math
import shutil
import plistlib
from xml.etree import ElementTree as ET
from xml.dom import minidom

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import build as varlib_build
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.designspaceLib import (
    DesignSpaceDocument,
    AxisDescriptor,
    SourceDescriptor,
    InstanceDescriptor,
)
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildStatTable


# =============================================================================
# 1. FONT SPECIFICATIONS & METRICS (Matched to Source Han Sans / 思源黑體)
# =============================================================================

FAMILY_NAME = "ElectionSymbol"
VERSION_STR = "Version 1.000"
VERSION_NUM = 1.0
VENDOR_ID = "ELEC"

UPM = 1000
ADVANCE_WIDTH = 1000
ASCENT = 880
DESCENT = -120
WIN_ASCENT = 920
WIN_DESCENT = 160
CAP_HEIGHT = 733
X_HEIGHT = 543

# Exact CJK full-width optical center: (500, 380)
CX = 500.0
CY = 380.0

# User-specified weight table
WEIGHT_INSTANCES = [
    ("EL", "ExtraLight", 200),
    ("L",  "Light",      300),
    ("N",  "Normal",     350),
    ("R",  "Regular",    400),
    ("M",  "Medium",     500),
    ("SB", "SemiBold",   600),
    ("B",  "Bold",       700),
    ("H",  "Heavy",      900),
]

# 3 Interpolation Masters (ExtraLight 200, Regular 400 [Default], Heavy 900)
# Optically calibrated to Source Han Sans stroke weight progression
MASTER_PARAMS = {
    200: {
        "style": "ExtraLight",
        "abbr": "EL",
        "stamp_r": 418.0, "stamp_s": 26.0,
        "chk_L1": 335.0,  "chk_L2": 685.0, "chk_s": 28.0,
        "crs_L": 415.0,   "crs_s": 28.0,
        "tri_r": 460.0,   "tri_s": 28.0,   "tri_yshift": -10.0,
        "notdef_s": 28.0,
    },
    400: {
        "style": "Regular",
        "abbr": "R",
        "stamp_r": 425.0, "stamp_s": 56.0,
        "chk_L1": 338.0,  "chk_L2": 690.0, "chk_s": 66.0,
        "crs_L": 415.0,   "crs_s": 66.0,
        "tri_r": 468.0,   "tri_s": 64.0,   "tri_yshift": -10.0,
        "notdef_s": 60.0,
    },
    900: {
        "style": "Heavy",
        "abbr": "H",
        "stamp_r": 436.0, "stamp_s": 116.0,
        "chk_L1": 344.0,  "chk_L2": 700.0, "chk_s": 148.0,
        "crs_L": 418.0,   "crs_s": 148.0,
        "tri_r": 482.0,   "tri_s": 136.0,  "tri_yshift": -10.0,
        "notdef_s": 120.0,
    },
}

GLYPH_ORDER = [
    ".notdef",
    "stamp.h",    # Type 1: 橫躺 (0 deg)
    "stamp.v",    # Type 2: 直立 (-90 deg)
    "stamp.d",    # Type 3: 歪45° (-45 deg)
    "checkmark",  # Google Sans perpendicular checkmark (90 deg)
    "cross",      # Google Sans cross (90 deg)
    "triangle",   # Google Sans hollow equilateral triangle
]

# Multi-mapping cmap: Standard Unicode + Private Use Area + ASCII letters
CMAP = {
    # Stamp Type 1 (橫躺 0°)
    0x25EF: "stamp.h",  # ◯ LARGE CIRCLE
    0x25CB: "stamp.h",  # ○ WHITE CIRCLE
    0xE000: "stamp.h",  # PUA
    0x006F: "stamp.h",  # o
    0x004F: "stamp.h",  # O

    # Stamp Type 2 (直立 -90°)
    0x2B55: "stamp.v",  # ⭕ HEAVY LARGE CIRCLE
    0x25CE: "stamp.v",  # ◎ BULLSEYE
    0xE001: "stamp.v",  # PUA
    0x0075: "stamp.v",  # u (Upright)
    0x0055: "stamp.v",  # U

    # Stamp Type 3 (歪45°)
    0x25C9: "stamp.d",  # ◉ FISHEYE
    0x25CF: "stamp.d",  # ● BLACK CIRCLE
    0xE002: "stamp.d",  # PUA
    0x0073: "stamp.d",  # s (Slanted)
    0x0053: "stamp.d",  # S

    # Checkmark (打勾)
    0x2713: "checkmark",  # ✓ CHECK MARK
    0x2714: "checkmark",  # ✔ HEAVY CHECK MARK
    0xE003: "checkmark",  # PUA
    0x0076: "checkmark",  # v
    0x0056: "checkmark",  # V

    # Cross (打叉)
    0x2715: "cross",  # ✕ MULTIPLICATION X
    0x2716: "cross",  # ✖ HEAVY MULTIPLICATION X
    0x2717: "cross",  # ✗ BALLOT X
    0x00D7: "cross",  # × MULTIPLICATION SIGN
    0xE004: "cross",  # PUA
    0x0078: "cross",  # x
    0x0058: "cross",  # X

    # Triangle (空心三角形)
    0x25B3: "triangle",  # △ WHITE UP-POINTING TRIANGLE
    0x25B5: "triangle",  # ▵ WHITE UP-POINTING SMALL TRIANGLE
    0xE005: "triangle",  # PUA
    0x0074: "triangle",  # t
    0x0054: "triangle",  # T
}

GLYPH_UNICODES = {g: [] for g in GLYPH_ORDER}
for cp, gname in sorted(CMAP.items()):
    GLYPH_UNICODES[gname].append(cp)

FEATURES_FEA = """\
languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem hani dflt;

feature aalt {
    feature ss01;
    feature ss02;
    feature ss03;
} aalt;

feature ss01 {
    featureNames {
        name "Stamp Type 1 (Horizontal)";
        name 3 1 0x0404 "\\5708\\9078\\5370\\6587 Type 1\\FF08\\6A6B\\8EBA\\FF09";
    };
    sub stamp.v by stamp.h;
    sub stamp.d by stamp.h;
} ss01;

feature ss02 {
    featureNames {
        name "Stamp Type 2 (Upright)";
        name 3 1 0x0404 "\\5708\\9078\\5370\\6587 Type 2\\FF08\\76F4\\7ACB\\FF09";
    };
    sub stamp.h by stamp.v;
    sub stamp.d by stamp.v;
} ss02;

feature ss03 {
    featureNames {
        name "Stamp Type 3 (Tilted 45 deg)";
        name 3 1 0x0404 "\\5708\\9078\\5370\\6587 Type 3\\FF08\\6B6A45\\00B0\\FF09";
    };
    sub stamp.h by stamp.d;
    sub stamp.v by stamp.d;
} ss03;
"""


# =============================================================================
# 2. PARAMETRIC QUADRATIC BEZIER OUTLINE GENERATORS (Zero-Overlap, Interpolation-Safe)
# =============================================================================

def quad_arc_points(cx, cy, r, theta_start, theta_end, n_segs):
    dtheta = (theta_end - theta_start) / n_segs
    r_ctrl = r / math.cos(dtheta / 2.0)
    pts = []
    for i in range(n_segs):
        t0 = theta_start + i * dtheta
        tm = t0 + dtheta / 2.0
        t1 = theta_start + (i + 1) * dtheta
        if i == 0:
            pts.append((cx + r * math.cos(t0), cy + r * math.sin(t0), True))
        pts.append((cx + r_ctrl * math.cos(tm), cy + r_ctrl * math.sin(tm), False))
        pts.append((cx + r * math.cos(t1), cy + r * math.sin(t1), True))
    return pts


def rotate_contour(pts, angle_deg, cx=CX, cy=CY):
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    return [
        (cx + (x - cx) * c - (y - cy) * s,
         cy + (x - cx) * s + (y - cy) * c,
         on)
        for (x, y, on) in pts
    ]


def round_contours(contours):
    return [[(int(round(x)), int(round(y)), on) for (x, y, on) in c] for c in contours]


def build_notdef_contours(stroke):
    x0, y0, x1, y1 = 150.0, 20.0, 850.0, 740.0
    s = stroke
    outer = [(x0, y0, True), (x0, y1, True), (x1, y1, True), (x1, y0, True)]
    inner = [(x0 + s, y0 + s, True), (x1 - s, y0 + s, True),
             (x1 - s, y1 - s, True), (x0 + s, y1 - s, True)]
    return [outer, inner]


def build_stamp_contours(r_out, stroke, rot_deg=0.0):
    h = stroke / 2.0
    r_in = r_out - stroke
    alpha = math.asin(h / r_in)

    # Outer circle CW (8 quadratic segments, drop duplicate closing on-curve)
    outer = quad_arc_points(CX, CY, r_out, 0.0, -2.0 * math.pi, 8)[:-1]

    # Counter 1: Top semicircle (CCW)
    c1 = quad_arc_points(CX, CY, r_in, alpha, math.pi - alpha, 4)

    # Counter 2: Bottom-left 135-deg sector (CCW)
    c2_arc = quad_arc_points(CX, CY, r_in, math.pi + alpha, 1.75 * math.pi - alpha, 3)
    p2 = (CX - (math.sqrt(2.0) - 1.0) * h, CY - h, True)
    c2 = c2_arc + [p2]

    # Counter 3: Bottom-right 45-deg sector (CCW)
    c3_arc = quad_arc_points(CX, CY, r_in, 1.75 * math.pi + alpha, 2.0 * math.pi - alpha, 2)
    p3 = (CX + (math.sqrt(2.0) + 1.0) * h, CY - h, True)
    c3 = c3_arc + [p3]

    contours = [outer, c1, c2, c3]
    if rot_deg != 0.0:
        contours = [rotate_contour(c, rot_deg) for c in contours]
    return contours


def build_checkmark_contours(L1, L2, stroke):
    h = stroke / 2.0
    s2 = math.sqrt(2.0) / 2.0
    local_pts = [
        (-L1 * s2 + h * s2, L1 * s2 + h * s2),
        (0.0,               math.sqrt(2.0) * h),
        (L2 * s2 - h * s2,  L2 * s2 + h * s2),
        (L2 * s2 + h * s2,  L2 * s2 - h * s2),
        (0.0,              -math.sqrt(2.0) * h),
        (-L1 * s2 - h * s2, L1 * s2 - h * s2),
    ]
    area = sum(
        local_pts[i][0] * local_pts[(i + 1) % 6][1] - local_pts[(i + 1) % 6][0] * local_pts[i][1]
        for i in range(6)
    )
    if area > 0:
        local_pts = list(reversed(local_pts))

    xs = [p[0] for p in local_pts]
    ys = [p[1] for p in local_pts]
    dx = CX - (min(xs) + max(xs)) / 2.0
    dy = CY - (min(ys) + max(ys)) / 2.0
    return [[(x + dx, y + dy, True) for (x, y) in local_pts]]


def build_cross_contours(arm_half_len, stroke):
    h = stroke / 2.0
    L = arm_half_len
    plus_cw = [
        (-h,  L), ( h,  L),
        ( h,  h), ( L,  h),
        ( L, -h), ( h, -h),
        ( h, -L), (-h, -L),
        (-h, -h), (-L, -h),
        (-L,  h), (-h,  h),
    ]
    s2 = math.sqrt(2.0) / 2.0
    return [[(CX + (x - y) * s2, CY + (x + y) * s2, True) for (x, y) in plus_cw]]


def build_triangle_contours(r_outer, stroke, y_shift=-10.0):
    r_in = r_outer - 2.0 * stroke
    cy_tri = CY + y_shift - 0.25 * r_outer
    angles_cw = [math.radians(90), math.radians(-30), math.radians(210)]
    angles_ccw = [math.radians(90), math.radians(210), math.radians(-30)]
    outer = [(CX + r_outer * math.cos(a), cy_tri + r_outer * math.sin(a), True) for a in angles_cw]
    inner = [(CX + r_in * math.cos(a), cy_tri + r_in * math.sin(a), True) for a in angles_ccw]
    return [outer, inner]


def generate_master_glyphs(wght):
    p = MASTER_PARAMS[wght]
    raw = {
        ".notdef":   build_notdef_contours(p["notdef_s"]),
        "stamp.h":   build_stamp_contours(p["stamp_r"], p["stamp_s"], 0.0),
        "stamp.v":   build_stamp_contours(p["stamp_r"], p["stamp_s"], -90.0),
        "stamp.d":   build_stamp_contours(p["stamp_r"], p["stamp_s"], -45.0),
        "checkmark": build_checkmark_contours(p["chk_L1"], p["chk_L2"], p["chk_s"]),
        "cross":     build_cross_contours(p["crs_L"], p["crs_s"]),
        "triangle":  build_triangle_contours(p["tri_r"], p["tri_s"], p["tri_yshift"]),
    }
    return {k: round_contours(v) for k, v in raw.items()}


# =============================================================================
# 3. BUILD TRUETYPE MASTER FONTS -> VARIABLE FONT -> STATIC INSTANCES + WOFF2
# =============================================================================

def contours_to_ttglyph(contours):
    pen = TTGlyphPen(None)
    for pts in contours:
        n = len(pts)
        assert pts[0][2] is True, "Contour must start with on-curve point"
        pen.moveTo((pts[0][0], pts[0][1]))
        i = 1
        while i < n:
            x, y, on = pts[i]
            if on:
                pen.lineTo((x, y))
                i += 1
            else:
                nxt = pts[(i + 1) % n]
                assert nxt[2] is True
                pen.qCurveTo((x, y), (nxt[0], nxt[1]))
                i += 2
        pen.closePath()
    return pen.glyph()


def build_master_ttf(wght, out_path):
    p = MASTER_PARAMS[wght]
    style = p["style"]
    glyph_contours = generate_master_glyphs(wght)

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(GLYPH_ORDER)
    fb.setupCharacterMap(CMAP)

    tt_glyphs = {g: contours_to_ttglyph(glyph_contours[g]) for g in GLYPH_ORDER}
    fb.setupGlyf(tt_glyphs)

    metrics = {}
    for g in GLYPH_ORDER:
        tt_glyphs[g].recalcBounds(fb.font["glyf"])
        lsb = tt_glyphs[g].xMin if tt_glyphs[g].numberOfContours > 0 else 0
        metrics[g] = (ADVANCE_WIDTH, lsb)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=0)

    name_strings = {
        "familyName": FAMILY_NAME,
        "styleName": style,
        "uniqueFontIdentifier": f"{VERSION_NUM:.3f};{VENDOR_ID};{FAMILY_NAME}-{style}",
        "fullName": f"{FAMILY_NAME} {style}",
        "version": VERSION_STR,
        "psName": f"{FAMILY_NAME}-{style}",
        "copyright": "Generated for Election Symbol Typography (Source Han Sans compatible metrics).",
        "designer": "ElectionSymbol Font Project",
    }
    fb.setupNameTable(name_strings)

    fb.setupOS2(
        version=4,
        usWeightClass=wght,
        usWidthClass=5,
        fsType=0,
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=0,
        usWinAscent=WIN_ASCENT,
        usWinDescent=WIN_DESCENT,
        sCapHeight=CAP_HEIGHT,
        sxHeight=X_HEIGHT,
        achVendID=VENDOR_ID,
        fsSelection=(0x0080 | 0x0100 | 0x0040),
        ulUnicodeRange1=0x00000001 | (1 << 31),
        ulUnicodeRange2=(1 << (46 - 32)) | (1 << (47 - 32)) | (1 << (60 - 32)),
    )
    fb.setupPost(keepGlyphNames=True)
    fb.setupHead(unitsPerEm=UPM, fontRevision=VERSION_NUM, macStyle=0)
    fb.setupMaxp()

    addOpenTypeFeaturesFromString(fb.font, FEATURES_FEA)

    fb.save(out_path)
    return fb.font


def set_name_record(name_table, name_id, text):
    # Remove any legacy Mac (platformID=1) record for this nameID to avoid RIBBI conflicts
    name_table.names = [r for r in name_table.names if not (r.nameID == name_id and r.platformID == 1)]
    name_table.setName(text, name_id, 3, 1, 0x0409)


def configure_variable_font_metadata(vf):
    nt = vf["name"]
    set_name_record(nt, 1, FAMILY_NAME)
    set_name_record(nt, 2, "Regular")
    set_name_record(nt, 3, f"{VERSION_NUM:.3f};{VENDOR_ID};{FAMILY_NAME}-Regular")
    set_name_record(nt, 4, f"{FAMILY_NAME} Regular")
    set_name_record(nt, 5, VERSION_STR)
    set_name_record(nt, 6, f"{FAMILY_NAME}-Regular")
    set_name_record(nt, 16, FAMILY_NAME)
    set_name_record(nt, 17, "Regular")
    set_name_record(nt, 25, FAMILY_NAME)

    axes = [
        dict(
            tag="wght",
            name="Weight",
            ordering=0,
            values=[
                dict(value=200, name="ExtraLight"),
                dict(value=300, name="Light"),
                dict(value=350, name="Normal"),
                dict(value=400, name="Regular", flags=0x2, linkedValue=700),
                dict(value=500, name="Medium"),
                dict(value=600, name="SemiBold"),
                dict(value=700, name="Bold"),
                dict(value=900, name="Heavy"),
            ],
        )
    ]
    buildStatTable(vf, axes)


def configure_static_font_metadata(font, abbr, style_name, wght_val):
    nt = font["name"]
    nt.names = [r for r in nt.names if r.nameID != 25]

    if style_name == "Regular":
        family_id1 = FAMILY_NAME
        subfamily_id2 = "Regular"
        fs_sel = 0x0080 | 0x0100 | 0x0040
        mac_style = 0x0000
    elif style_name == "Bold":
        family_id1 = FAMILY_NAME
        subfamily_id2 = "Bold"
        fs_sel = 0x0080 | 0x0100 | 0x0020
        mac_style = 0x0001
    else:
        family_id1 = f"{FAMILY_NAME} {style_name}"
        subfamily_id2 = "Regular"
        fs_sel = 0x0080 | 0x0100 | 0x0040
        mac_style = 0x0000

    full_name = f"{FAMILY_NAME} {style_name}"
    ps_name = f"{FAMILY_NAME}-{style_name}"

    set_name_record(nt, 1, family_id1)
    set_name_record(nt, 2, subfamily_id2)
    set_name_record(nt, 3, f"{VERSION_NUM:.3f};{VENDOR_ID};{ps_name}")
    set_name_record(nt, 4, full_name)
    set_name_record(nt, 5, VERSION_STR)
    set_name_record(nt, 6, ps_name)
    set_name_record(nt, 16, FAMILY_NAME)
    set_name_record(nt, 17, style_name)

    font["OS/2"].usWeightClass = wght_val
    font["OS/2"].fsSelection = fs_sel
    font["head"].macStyle = mac_style

    if "STAT" in font:
        del font["STAT"]
    val_entry = dict(value=wght_val, name=style_name)
    if style_name == "Regular":
        val_entry["flags"] = 0x2
        val_entry["linkedValue"] = 700
    buildStatTable(font, [dict(tag="wght", name="Weight", ordering=0, values=[val_entry])])


# =============================================================================
# 4. EXPORT UFO v3 MASTERS, DESIGNSPACE v5, AND SVG VECTORS
# =============================================================================

def prettify_xml(elem):
    raw = ET.tostring(elem, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8")


def write_glif(glyph_name, contours, unicodes, out_path):
    glyph_el = ET.Element("glyph", {"name": glyph_name, "format": "2"})
    ET.SubElement(glyph_el, "advance", {"width": str(ADVANCE_WIDTH)})
    for cp in unicodes:
        ET.SubElement(glyph_el, "unicode", {"hex": f"{cp:04X}"})

    outline_el = ET.SubElement(glyph_el, "outline")
    for pts in contours:
        contour_el = ET.SubElement(outline_el, "contour")
        n = len(pts)
        for i, (x, y, on) in enumerate(pts):
            attrib = {"x": str(x), "y": str(y)}
            if on:
                prev_on = pts[(i - 1) % n][2]
                attrib["type"] = "line" if prev_on else "qcurve"
            ET.SubElement(contour_el, "point", attrib)

    with open(out_path, "wb") as f:
        f.write(prettify_xml(glyph_el))


def glyph_filename(gname):
    safe = gname.replace(".", "_")
    if gname.startswith("."):
        safe = "_" + gname[1:].replace(".", "_")
    return f"{safe}.glif"


def export_ufo_master(wght, ufo_dir):
    p = MASTER_PARAMS[wght]
    style = p["style"]
    glyphs_data = generate_master_glyphs(wght)

    if os.path.exists(ufo_dir):
        shutil.rmtree(ufo_dir)
    glyphs_dir = os.path.join(ufo_dir, "glyphs")
    os.makedirs(glyphs_dir, exist_ok=True)

    with open(os.path.join(ufo_dir, "metainfo.plist"), "wb") as f:
        plistlib.dump({"creator": "org.electionsymbol.builder", "formatVersion": 3}, f)

    fontinfo = {
        "familyName": FAMILY_NAME,
        "styleName": style,
        "versionMajor": 1,
        "versionMinor": 0,
        "unitsPerEm": UPM,
        "ascender": ASCENT,
        "descender": DESCENT,
        "capHeight": CAP_HEIGHT,
        "xHeight": X_HEIGHT,
        "openTypeHeadCreated": "2026/12/30 00:00:00",
        "openTypeHheaAscender": ASCENT,
        "openTypeHheaDescender": DESCENT,
        "openTypeHheaLineGap": 0,
        "openTypeOS2WeightClass": wght,
        "openTypeOS2WidthClass": 5,
        "openTypeOS2TypoAscender": ASCENT,
        "openTypeOS2TypoDescender": DESCENT,
        "openTypeOS2TypoLineGap": 0,
        "openTypeOS2WinAscent": WIN_ASCENT,
        "openTypeOS2WinDescent": WIN_DESCENT,
        "openTypeOS2VendorID": VENDOR_ID,
        "openTypeOS2Selection": [7, 8],
        "postscriptFontName": f"{FAMILY_NAME}-{style}",
        "postscriptFullName": f"{FAMILY_NAME} {style}",
    }
    with open(os.path.join(ufo_dir, "fontinfo.plist"), "wb") as f:
        plistlib.dump(fontinfo, f)

    with open(os.path.join(ufo_dir, "groups.plist"), "wb") as f:
        plistlib.dump({}, f)
    with open(os.path.join(ufo_dir, "kerning.plist"), "wb") as f:
        plistlib.dump({}, f)
    with open(os.path.join(ufo_dir, "lib.plist"), "wb") as f:
        plistlib.dump({"public.glyphOrder": GLYPH_ORDER}, f)
    with open(os.path.join(ufo_dir, "layercontents.plist"), "wb") as f:
        plistlib.dump([["public.default", "glyphs"]], f)

    with open(os.path.join(ufo_dir, "features.fea"), "w", encoding="utf-8") as f:
        f.write(FEATURES_FEA)

    contents = {}
    for gname in GLYPH_ORDER:
        fname = glyph_filename(gname)
        contents[gname] = fname
        write_glif(gname, glyphs_data[gname], GLYPH_UNICODES[gname], os.path.join(glyphs_dir, fname))
    with open(os.path.join(glyphs_dir, "contents.plist"), "wb") as f:
        plistlib.dump(contents, f)


def export_designspace(ds_path, master_rel_paths):
    doc = DesignSpaceDocument()
    doc.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=200, default=400, maximum=900))

    for wght, rel_path in master_rel_paths.items():
        style = MASTER_PARAMS[wght]["style"]
        doc.addSource(SourceDescriptor(
            path=rel_path,
            filename=rel_path,
            familyName=FAMILY_NAME,
            styleName=style,
            name=f"{FAMILY_NAME}-{style}",
            location={"Weight": wght},
            copyLib=(wght == 400),
            copyInfo=(wght == 400),
            copyGroups=(wght == 400),
            copyFeatures=(wght == 400),
        ))

    for abbr, style, wght in WEIGHT_INSTANCES:
        doc.addInstance(InstanceDescriptor(
            familyName=FAMILY_NAME,
            styleName=style,
            name=f"{FAMILY_NAME}-{style}",
            postScriptFontName=f"{FAMILY_NAME}-{style}",
            styleMapFamilyName=FAMILY_NAME if style in ("Regular", "Bold") else f"{FAMILY_NAME} {style}",
            styleMapStyleName="bold" if style == "Bold" else "regular",
            location={"Weight": wght},
            filename=f"../static/ttf/{FAMILY_NAME}-{style}.ttf",
        ))

    doc.write(ds_path)


def contours_to_svg_d(contours):
    def ty(y):
        return ASCENT - y

    parts = []
    for pts in contours:
        n = len(pts)
        parts.append(f"M {pts[0][0]} {ty(pts[0][1])}")
        i = 1
        while i < n:
            x, y, on = pts[i]
            if on:
                parts.append(f"L {x} {ty(y)}")
                i += 1
            else:
                nxt = pts[(i + 1) % n]
                parts.append(f"Q {x} {ty(y)} {nxt[0]} {ty(nxt[1])}")
                i += 2
        parts.append("Z")
    return " ".join(parts)


def export_svgs(svg_root):
    os.makedirs(svg_root, exist_ok=True)
    for wght, p in MASTER_PARAMS.items():
        style = p["style"]
        mdir = os.path.join(svg_root, f"{p['abbr']}_{style}_{wght}")
        os.makedirs(mdir, exist_ok=True)
        glyphs = generate_master_glyphs(wght)
        for gname in GLYPH_ORDER:
            if gname == ".notdef":
                continue
            d = contours_to_svg_d(glyphs[gname])
            svg = (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">\n'
                f'  <title>{FAMILY_NAME} {style} ({wght}) - {gname}</title>\n'
                f'  <path d="{d}" fill="#000000" fill-rule="nonzero"/>\n'
                f'</svg>\n'
            )
            with open(os.path.join(mdir, f"{gname}.svg"), "w", encoding="utf-8") as f:
                f.write(svg)


def write_specimen_html(out_path):
    html = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ElectionSymbol — 可變選舉符號字型測試頁</title>
<style>
  @font-face {
    font-family: 'ElectionSymbolVF';
    src: url('./variable/ElectionSymbol-VF.woff2') format('woff2-variations'),
         url('./variable/ElectionSymbol-VF.ttf') format('truetype-variations');
    font-weight: 200 900;
    font-display: swap;
  }
  :root { --wght: 400; }
  body {
    font-family: "Noto Sans TC", "Source Han Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
    max-width: 1080px; margin: 40px auto; padding: 0 24px;
    color: #1a1a1a; background: #fafafa; line-height: 1.6;
  }
  h1 { font-size: 28px; margin-bottom: 6px; }
  .sub { color: #555; margin-bottom: 24px; }
  .card {
    background: #fff; border: 1px solid #e5e5e5; border-radius: 12px;
    padding: 24px; margin-bottom: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.03);
  }
  .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; margin-bottom: 20px; }
  .controls input[type="range"] { width: 280px; }
  .presets { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px; }
  .presets button {
    border: 1px solid #d0d0d0; background: #fff; border-radius: 6px;
    padding: 5px 11px; cursor: pointer; font-size: 13px;
  }
  .presets button:hover, .presets button.active { background: #1a1a1a; color: #fff; border-color: #1a1a1a; }
  .vf-stage {
    font-family: 'ElectionSymbolVF', "Noto Sans TC", "Source Han Sans TC", sans-serif;
    font-variation-settings: 'wght' var(--wght);
    font-weight: var(--wght);
    font-size: 84px; letter-spacing: 0.12em;
    padding: 18px 0; border-top: 1px solid #eee; border-bottom: 1px solid #eee;
    display: flex; flex-wrap: wrap; gap: 20px; align-items: center;
  }
  .stamp-red { color: #d62828; }
  .inline-demo {
    font-family: 'ElectionSymbolVF', "Noto Sans TC", "Source Han Sans TC", sans-serif;
    font-variation-settings: 'wght' var(--wght);
    font-weight: var(--wght);
    font-size: 32px; margin-top: 18px;
  }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { border-bottom: 1px solid #eee; padding: 10px 8px; text-align: left; }
  th { color: #555; font-weight: 600; }
  .glyph-cell {
    font-family: 'ElectionSymbolVF', sans-serif;
    font-size: 38px; letter-spacing: 0.18em;
  }
  code { background: #f0f0f0; padding: 2px 6px; border-radius: 4px; font-size: 13px; }
</style>
</head>
<body>
  <h1>ElectionSymbol 可變式選舉符號字型</h1>
  <p class="sub">對齊思源黑體 1000 UPM 全形等寬度量｜可變字重軸 <code>wght 200–900</code>｜支援常用碼位、私用區、英文字母與 OpenType <code>ss01–ss03</code></p>

  <div class="card">
    <div class="controls">
      <label><strong>字重 (wght):</strong> <span id="wval">400</span></label>
      <input id="slider" type="range" min="200" max="900" step="1" value="400" />
      <label><input id="redToggle" type="checkbox" checked /> 印泥紅預覽</label>
    </div>
    <div class="presets" id="presets"></div>
    <div class="vf-stage" id="stage">
      <span class="stamp-red">◯ ◎ ●</span>
      <span>✓ ✕ △</span>
    </div>
    <div class="inline-demo">
      混排預覽：1號候選人 <span class="stamp-red">◯</span>（有效票 ✓）／ 廢票 ✕ ／ 複審 △ ／ 直立 <span class="stamp-red">◎</span> ／ 歪45° <span class="stamp-red">●</span>
    </div>
  </div>

  <div class="card">
    <h2>附表 8 種字重總覽</h2>
    <table>
      <thead>
        <tr><th>縮寫</th><th>字重代號</th><th>wght</th><th>六個符號（◯ ◎ ● ✓ ✕ △）</th></tr>
      </thead>
      <tbody id="weightTable"></tbody>
    </table>
  </div>

  <div class="card">
    <h2>Unicode 碼位與快速鍵對照表</h2>
    <table>
      <thead>
        <tr><th>符號</th><th>Glyph Name</th><th>常用碼位</th><th>私用區 (PUA)</th><th>英文字母</th><th>OpenType</th></tr>
      </thead>
      <tbody>
        <tr><td class="glyph-cell stamp-red">◯</td><td><code>stamp.h</code></td><td><code>U+25EF</code> (◯), <code>U+25CB</code> (○)</td><td><code>U+E000</code></td><td><code>o</code> / <code>O</code></td><td>預設 / <code>ss01</code></td></tr>
        <tr><td class="glyph-cell stamp-red">◎</td><td><code>stamp.v</code></td><td><code>U+2B55</code> (⭕), <code>U+25CE</code> (◎)</td><td><code>U+E001</code></td><td><code>u</code> / <code>U</code></td><td><code>ss02</code></td></tr>
        <tr><td class="glyph-cell stamp-red">●</td><td><code>stamp.d</code></td><td><code>U+25C9</code> (◉), <code>U+25CF</code> (●)</td><td><code>U+E002</code></td><td><code>s</code> / <code>S</code></td><td><code>ss03</code></td></tr>
        <tr><td class="glyph-cell">✓</td><td><code>checkmark</code></td><td><code>U+2713</code> (✓), <code>U+2714</code> (✔)</td><td><code>U+E003</code></td><td><code>v</code> / <code>V</code></td><td>—</td></tr>
        <tr><td class="glyph-cell">✕</td><td><code>cross</code></td><td><code>U+2715</code> (✕), <code>U+2716</code> (✖), <code>U+2717</code> (✗), <code>U+00D7</code> (×)</td><td><code>U+E004</code></td><td><code>x</code> / <code>X</code></td><td>—</td></tr>
        <tr><td class="glyph-cell">△</td><td><code>triangle</code></td><td><code>U+25B3</code> (△), <code>U+25B5</code> (▵)</td><td><code>U+E005</code></td><td><code>t</code> / <code>T</code></td><td>—</td></tr>
      </tbody>
    </table>
  </div>

<script>
const weights = [
  ["EL", "ExtraLight", 200],
  ["L",  "Light",      300],
  ["N",  "Normal",     350],
  ["R",  "Regular",    400],
  ["M",  "Medium",     500],
  ["SB", "SemiBold",   600],
  ["B",  "Bold",       700],
  ["H",  "Heavy",      900],
];
const slider = document.getElementById('slider');
const wval = document.getElementById('wval');
const presets = document.getElementById('presets');
const tbody = document.getElementById('weightTable');
const redToggle = document.getElementById('redToggle');

function setWeight(v) {
  document.documentElement.style.setProperty('--wght', v);
  slider.value = v;
  wval.textContent = v;
  document.querySelectorAll('#presets button').forEach(b => {
    b.classList.toggle('active', Number(b.dataset.w) === Number(v));
  });
}

weights.forEach(([abbr, name, w]) => {
  const btn = document.createElement('button');
  btn.textContent = `${abbr} ${name} (${w})`;
  btn.dataset.w = w;
  btn.onclick = () => setWeight(w);
  presets.appendChild(btn);

  const tr = document.createElement('tr');
  tr.innerHTML = `<td><strong>${abbr}</strong></td><td>${name}</td><td><code>${w}</code></td>
    <td class="glyph-cell" style="font-variation-settings:'wght' ${w}; font-weight:${w};">
      <span class="stamp-red">◯ ◎ ●</span> ✓ ✕ △
    </td>`;
  tbody.appendChild(tr);
});

slider.addEventListener('input', e => setWeight(e.target.value));
redToggle.addEventListener('change', e => {
  document.querySelectorAll('.stamp-red').forEach(el => {
    el.style.color = e.target.checked ? '#d62828' : '#1a1a1a';
  });
});
setWeight(400);
</script>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)


# =============================================================================
# 5. MAIN BUILD PIPELINE
# =============================================================================

def main(out_root="ElectionSymbol_Dist"):
    if os.path.exists(out_root):
        shutil.rmtree(out_root)

    var_dir = os.path.join(out_root, "variable")
    static_ttf_dir = os.path.join(out_root, "static", "ttf")
    static_woff2_dir = os.path.join(out_root, "static", "woff2")
    src_dir = os.path.join(out_root, "sources")
    ufo_dir = os.path.join(src_dir, "ufo")
    svg_dir = os.path.join(src_dir, "svg")
    tmp_masters_dir = os.path.join(out_root, "_tmp_masters")

    for d in [var_dir, static_ttf_dir, static_woff2_dir, ufo_dir, svg_dir, tmp_masters_dir]:
        os.makedirs(d, exist_ok=True)

    # Step 1: Build master TTFs + UFO v3 masters
    master_ttf_paths = {}
    master_ufo_rel = {}
    for wght, p in MASTER_PARAMS.items():
        style = p["style"]
        ttf_path = os.path.join(tmp_masters_dir, f"{FAMILY_NAME}-{style}.ttf")
        build_master_ttf(wght, ttf_path)
        master_ttf_paths[wght] = ttf_path

        ufo_name = f"{FAMILY_NAME}-{style}.ufo"
        export_ufo_master(wght, os.path.join(ufo_dir, ufo_name))
        master_ufo_rel[wght] = f"ufo/{ufo_name}"

    # Step 2: Write DesignSpace v5 (for UFO sources) & temporary DesignSpace for varLib TTF build
    export_designspace(os.path.join(src_dir, f"{FAMILY_NAME}.designspace"), master_ufo_rel)

    ttf_ds = DesignSpaceDocument()
    ttf_ds.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=200, default=400, maximum=900))
    for wght, ttf_path in master_ttf_paths.items():
        style = MASTER_PARAMS[wght]["style"]
        ttf_ds.addSource(SourceDescriptor(
            path=ttf_path,
            familyName=FAMILY_NAME,
            styleName=style,
            location={"Weight": wght},
            copyLib=(wght == 400),
            copyInfo=(wght == 400),
            copyGroups=(wght == 400),
            copyFeatures=(wght == 400),
        ))
    for abbr, style, wght in WEIGHT_INSTANCES:
        ttf_ds.addInstance(InstanceDescriptor(
            familyName=FAMILY_NAME,
            styleName=style,
            name=f"{FAMILY_NAME}-{style}",
            postScriptFontName=f"{FAMILY_NAME}-{style}",
            location={"Weight": wght},
        ))

    # Step 3: Compile Variable Font via fontTools.varLib
    vf, _, _ = varlib_build(ttf_ds)
    configure_variable_font_metadata(vf)

    vf_ttf_path = os.path.join(var_dir, f"{FAMILY_NAME}-VF.ttf")
    vf_woff2_path = os.path.join(var_dir, f"{FAMILY_NAME}-VF.woff2")
    vf.save(vf_ttf_path)

    vf_w2 = TTFont(vf_ttf_path)
    vf_w2.flavor = "woff2"
    vf_w2.save(vf_woff2_path)
    print(f"Built Variable Fonts:\n  - {vf_ttf_path}\n  - {vf_woff2_path}")

    # Step 4: Instantiate all 8 Static Weights (TTF + WOFF2)
    print("Building Static Weight Instances:")
    for abbr, style, wght in WEIGHT_INSTANCES:
        vf_fresh = TTFont(vf_ttf_path)
        static_font = instantiateVariableFont(vf_fresh, {"wght": wght}, inplace=True)
        configure_static_font_metadata(static_font, abbr, style, wght)

        s_ttf = os.path.join(static_ttf_dir, f"{FAMILY_NAME}-{style}.ttf")
        s_woff2 = os.path.join(static_woff2_dir, f"{FAMILY_NAME}-{style}.woff2")
        static_font.save(s_ttf)

        s_w2 = TTFont(s_ttf)
        s_w2.flavor = "woff2"
        s_w2.save(s_woff2)
        print(f"  - {abbr:2s} / {style:10s} ({wght}) -> TTF & WOFF2")

    # Step 5: Export SVG masters + HTML specimen + copy build script
    export_svgs(svg_dir)
    write_specimen_html(os.path.join(out_root, "specimen.html"))
    script_src = os.path.abspath(__file__)
    if os.path.exists(script_src):
        shutil.copy2(script_src, os.path.join(out_root, "build_fonts.py"))

    # Clean temporary master TTFs
    shutil.rmtree(tmp_masters_dir)
    print(f"\nBuild complete! Output directory: {out_root}")


if __name__ == "__main__":
    main()
