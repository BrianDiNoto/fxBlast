"""
nuke_sheet.py -- a Nuke contact sheet of one version's cameras.

Writes a .nk script (plain text, Nuke is not needed):
    Reads -> ContactSheet, over a white Constant -> Reformat 0.5 -> FX Write

The FX Write node is the studio's gizmo saved as a Write: it works when
Nuke is launched through the studio rez package.

Saved as <task>/nuke/scripts/<prefix>_v###.nk (pipeline naming).

No Maya or Qt imports -- pure Python.
"""

from __future__ import annotations

import math
import os
import re

from .layout import COMP

# Tile order: the fxLineUp walkthrough rig first, the rest alphabetical
VIEW_ORDER = (("front",), ("rear", "back"), ("left",), ("right",),
              ("ceiling", "top"), ("floor", "bottom"))
FILE_TYPES = {"jpg": "jpeg", "png": "png"}
GAP        = 10
SCALE      = 0.5

# Colour management as the studio's Nuke scripts have it; the FX Write's
# display/view (ACES / sRGB) need this config.
_ROOT_COLOR = """ colorManagement OCIO
 OCIO_config aces_1.2
 defaultViewerLUT "OCIO LUTs"
 workingSpaceLUT scene_linear
 monitorLut "sRGB (ACES)"
 monitorOutLUT "sRGB (ACES)"
 int8Lut matte_paint
 int16Lut texture_paint
 logLut compositing_log
 floatLut scene_linear
"""

_WRITE = r'''Write {
 file "\[python JOB()]/render/\[python ELEM()]/\[python ELEM()].%04d.exr"
 ocioColorspace scene_linear
 display ACES
 view sRGB
 name Scan
 label "\n    JOB: \[python JOB(label=True)]  .\n    "
 xpos {x}
 ypos {y}
}
'''


def grid(n: int) -> tuple:
    """(columns, rows) for n tiles: one row up to 3, else near-square."""
    if n <= 3:
        return max(n, 1), 1
    cols = math.ceil(math.sqrt(n))
    return cols, math.ceil(n / cols)


def ordered(cams: list) -> list:
    """Front, rear, left, right, ceiling, floor first; then by name."""
    def key(c):
        low = c["name"].lower()
        parts = set(re.split(r"[^a-z0-9]+", low))     # whole words: not "laptop"
        rank = next((i for i, words in enumerate(VIEW_ORDER)
                     if parts.intersection(words)), len(VIEW_ORDER))
        return rank, low
    return sorted(cams, key=key)


def prefix_of(frames_template: str) -> str:
    """Context part of the frame file name (<prefix>_<COMP>_<VER>...), "" if none."""
    base = os.path.basename(frames_template.replace("\\", "/"))
    i = base.find(f"_{COMP}_")
    return base[:i] if i > 0 else ""


def _q(s: str) -> str:
    """A knob value, quoted for Tcl when it needs it."""
    if not re.search(r'[\s{}\[\]"$;\\]', s):
        return s
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("[", "\\[") + '"'


def _fmt(w: int, h: int, name: str = "") -> str:
    return f'"{w} {h} 0 0 {w} {h} 1 {name}"'


def build(cams: list, nk_path: str) -> str:
    """The .nk text. cams: dicts with name, pattern ('.../NAME.####.jpg'),
    ext, size (w, h), first, last."""
    cams = ordered(cams)
    cols, rows = grid(len(cams))
    bw, bh = max((c["size"] for c in cams), key=lambda s: s[0] * s[1])
    tw, th = bw // 2, bh // 2
    sw, sh = cols * tw, rows * th
    fw, fh = int(round(sw * SCALE)), int(round(sh * SCALE))
    first = min(c["first"] for c in cams)
    last  = max(c["last"] for c in cams)
    mid   = (len(cams) - 1) * 110 // 2

    out = ["version 15.1 v2\n",
           "Root {\n inputs 0\n"
           f" name {_q(nk_path.replace(chr(92), '/'))}\n"
           f" first_frame {first}\n last_frame {last}\n lock_range true\n"
           f" format {_fmt(fw, fh)}\n" + _ROOT_COLOR + "}\n"]
    # Input 0 of a node is the last one written: Reads go in reverse
    used = set()
    names = []
    for c in cams:
        name = "Read_" + re.sub(r"[^A-Za-z0-9_]", "_", c["name"])
        base, i = name, 2
        while name in used:
            name, i = f"{base}_{i}", i + 1
        used.add(name); names.append(name)
    for i in reversed(range(len(cams))):
        c = cams[i]
        w, h = c["size"]
        out.append(
            "Read {\n inputs 0\n"
            f" file_type {FILE_TYPES.get(c['ext'], c['ext'])}\n"
            f" file {_q(c['pattern'].replace(chr(92), '/'))}\n"
            f" format {_fmt(w, h)}\n"
            f" first {c['first']}\n last {c['last']}\n"
            f" origfirst {c['first']}\n origlast {c['last']}\n"
            " origset true\n auto_alpha true\n"
            f" name {names[i]}\n xpos {i * 110}\n ypos 0\n}}\n")
    out.append(
        f"ContactSheet {{\n inputs {len(cams)}\n width {sw}\n height {sh}\n"
        f" rows {rows}\n columns {cols}\n gap {GAP}\n center true\n"
        f" roworder TopBottom\n name ContactSheet1\n xpos {mid}\n ypos 150\n}}\n")
    out.append(
        "Constant {\n inputs 0\n channels rgb\n color {1 1 1 0}\n"
        f" format {_fmt(sw, sh, 'fxBlastSheet')}\n name Constant1\n"
        f" xpos {mid + 180}\n ypos 100\n}}\n")
    out.append(f"Merge2 {{\n inputs 2\n name Merge1\n xpos {mid}\n ypos 220\n}}\n")
    out.append(f"Reformat {{\n type scale\n scale {SCALE}\n name Reformat1\n"
               f" xpos {mid}\n ypos 280\n}}\n")
    out.append(_WRITE.replace("{x}", str(mid)).replace("{y}", "360"))
    return "".join(out)


def next_path(task_dir: str, prefix: str) -> str:
    """<task>/nuke/scripts/<prefix>_v###.nk, the next free version."""
    folder = os.path.join(task_dir, "nuke", "scripts")
    pat = re.compile(re.escape(prefix) + r"_v(\d+)\.nk", re.IGNORECASE)
    try:
        nums = [int(m.group(1)) for f in os.listdir(folder) for m in [pat.fullmatch(f)] if m]
    except OSError:
        nums = []
    return os.path.join(folder, f"{prefix}_v{max(nums, default=0) + 1:03d}.nk")


def write(cams: list, task_dir: str, prefix: str) -> str:
    """Write the sheet as the next version; never overwrites. Returns the path."""
    path = next_path(task_dir, prefix)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    while True:
        try:
            with open(path, "x", encoding="utf-8", newline="\n") as f:
                f.write(build(cams, path))
            return path
        except FileExistsError:             # appeared since next_path looked
            n = int(re.search(r"_v(\d+)\.nk$", path).group(1)) + 1
            path = os.path.join(os.path.dirname(path), f"{prefix}_v{n:03d}.nk")
