#!/usr/bin/env python3
"""Vertical 2x4 SGI dial box, dimensions taken from the reference photo.

Photo ratios (measured on the image):
  panel W / knob D   ~ 3.5
  column pitch / D   ~ 2.0
  row pitch / D      ~ 1.1
  panel H / knob D   ~ 5.9

Chosen scale: knob OD 50 mm -> panel 182 x 305 mm, columns 104 mm,
rows 56 mm.  The knobs fill the upper part; the lower area hosts the
electronics.  Case depth 110 mm (ESP32 or Mega 2560).
"""

from __future__ import annotations
import math, os
import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.transformations import rotation_matrix, translation_matrix

# ---------------- dimensions (mm) ----------------
W, H, D = 182.0, 305.0, 110.0
PANEL_T = 4.0
T = 2.4
SPLIT_Z = 186.0
COL_X = [40.0, 144.0]
ROW_Z = [270.0, 214.0, 158.0, 102.0]   # top row first
KNOB_D = 50.0
PLUG_D = 30.0
KNOB_H = 12.0
LENS_H = 3.0
TPU_WALL = (KNOB_D - PLUG_D) / 2.0

# ---------------- helpers ----------------
def box(sx, sy, sz, cx, cy, cz):
    return trimesh.creation.box(extents=(sx, sy, sz)).apply_translation((cx, cy, cz))

def cy(r, h, cx, cy_, cz, sections=64):
    m = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    m.apply_transform(rotation_matrix(math.pi/2, [1, 0, 0]))
    return m.apply_translation((cx, cy_, cz))

def cz(r, h, cx, cy_, cz, sections=64):
    return trimesh.creation.cylinder(radius=r, height=h, sections=sections).apply_translation((cx, cy_, cz))

def diff(*m):
    return trimesh.boolean.difference(list(m), engine="manifold")

def union(*m):
    return trimesh.boolean.union(list(m), engine="manifold")

def inter(*m):
    return trimesh.boolean.intersection(list(m), engine="manifold")

def prism(points, z0, height):
    m = trimesh.creation.extrude_polygon(Polygon(points), height)
    return m.apply_translation((0, 0, z0))

def d_hole(r=3.15, flat=2.6, n=64):
    a = math.asin(flat / r)
    return [(r*math.cos(t), r*math.sin(t)) for t in np.linspace(a, -a, n)]

# ---------------- panel ----------------
def panel(z0, z1):
    zc, h = (z0+z1)/2, z1-z0
    m = box(W, PANEL_T, h, W/2, PANEL_T/2, zc)
    for x in COL_X:
        for z in ROW_Z:
            if not (z0 < z < z1):
                continue
            m = diff(m, cy(3.75, 10, x, PANEL_T/2, z))          # encoder bushing
            m = diff(m, cy(2.9, 1.2, x, 0.6, z-8.5))            # LED pocket (front)
            m = diff(m, cy(1.2, 6, x, PANEL_T/2, z-12.5))       # LED wires
    # four panel screws (top pair, bottom pair)
    for x in (12, W-12):
        for z in (12, H-12):
            if not (z0 < z < z1):
                continue
            m = diff(m, cy(1.7, 8, x, PANEL_T/2, z))
            csk = trimesh.creation.cone(radius=3.3, height=1.8)
            csk.apply_transform(rotation_matrix(math.pi/2, [1, 0, 0]))
            csk.apply_translation((x, 0.9, z))
            m = diff(m, csk)
    return m

# ---------------- case ----------------
def case(z0, z1):
    zc, h = (z0+z1)/2, z1-z0
    outer = box(W, D, h, W/2, PANEL_T + D/2, zc)
    inner = box(W-2*T, D-3, h-2*T, W/2, PANEL_T + (D-3)/2, zc)
    m = diff(outer, inner)
    # corner bosses aligned with the four panel screws (z = 12 / 293)
    for x in (T+4, W-T-4):
        for z in (12.0, H-12.0):
            if not (z0 < z < z1):
                continue
            b = box(8, 8, 8, x, PANEL_T+4, z)
            m = union(m, b)
            m = diff(m, cy(2.1, 8, x, PANEL_T+4, z))
    # back cut-outs (only lower case)
    if z0 == 0:
        m = diff(m,
                 box(25.4, 8, 19.4, 100, D+PANEL_T, 45),
                 cy(1.6, 8, 87.3, D+PANEL_T, 45),
                 cy(1.6, 8, 112.7, D+PANEL_T, 45),
                 box(26, 8, 20, 38, D+PANEL_T, 12))
        for x in (70, 80, 90):
            m = diff(m, box(3, 8, 16, x, D+PANEL_T, 90))
    return m

# ---------------- stand ----------------
def stand():
    base = box(W, 150, 8, W/2, 45, -4)
    # locating rim around the case footprint
    rim = box(W, 4, 2, W/2, PANEL_T+2, -1)
    rim2 = box(W, 4, 2, W/2, PANEL_T+D-2, -1)
    rim3 = box(4, D, 2, 2, PANEL_T+D/2, -1)
    rim4 = box(4, D, 2, W-2, PANEL_T+D/2, -1)
    return union(base, rim, rim2, rim3, rim4)

# ---------------- knobs ----------------
def knob_petg():
    """Local: base at y=0, axis -Y, lens front at y=-(KNOB_H+LENS_H).

    PETG plug Ø44 (structural + light guide), central lens Ø30 raised 3 mm.
    """
    body = cy(22, 10, 0, -5, 0, 96)                 # y = 0 .. -10
    lens = cy(15, 5, 0, -12.5, 0, 96)               # y = -10 .. -15
    hub = cy(6, 15, 0, -7.5, 0, 64)
    k = union(body, lens, hub)
    # annular cavity for the LED, open at the base
    cav = diff(cy(12, 12, 0, -5, 0), cy(6.1, 18, 0, -5, 0))
    k = diff(k, cav)
    bore = prism(d_hole(), -1, 18)
    bore.apply_transform(rotation_matrix(math.pi/2, [1, 0, 0]))
    k = diff(k, bore)
    # counterbore for the M7 bushing + set screw on the shaft
    k = diff(k, cy(4.3, 4.7, 0, -2.35, 0))
    k = diff(k, cz(1.25, 60, 0, 0, 0))
    return k

def knob_tpu():
    """TPU grip ring OD50 / ID30, height 12, local base y=0, axis -Y.

    Outer wall r22..25 + front flange r15..25 (2 mm).  The PETG plug Ø44
    sits inside; the lens Ø30 passes through the flange.
    """
    wall = diff(cy(25, 12, 0, -6, 0, 24), cy(22.1, 14, 0, -6, 0, 48))
    flange = diff(cy(25, 2, 0, -11, 0, 24), cy(15.1, 4, 0, -11, 0, 48))
    return union(wall, flange)

def fit_test():
    m = box(40, 5, 30, 20, 2.5, 15)
    m = diff(m, cy(3.75, 7, 11, 2.5, 15), cy(2.1, 7, 29, 2.5, 15))
    return m

# ---------------- export ----------------
def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    out = os.path.join(root, "stl")
    os.makedirs(out, exist_ok=True)
    parts = {
        "panel_upper": panel(SPLIT_Z, H),
        "panel_lower": panel(0, SPLIT_Z),
        "case_upper": case(SPLIT_Z, H),
        "case_lower": case(0, SPLIT_Z),
        "stand": stand(),
        "knob_petg": knob_petg(),
        "knob_tpu": knob_tpu(),
        "fit_test": fit_test(),
    }
    for n, m in parts.items():
        b = m.bounds
        print(f"{n:12s} watertight={m.is_watertight} vol={m.volume/1000:7.1f} "
              f"bbox={b[1][0]-b[0][0]:.1f}x{b[1][1]-b[0][1]:.1f}x{b[1][2]-b[0][2]:.1f}")
        m.export(os.path.join(out, n + ".stl"))
    print("STL ->", out)

def render_all():
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from build_enclosure import render
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(os.path.dirname(here), "renders_vertical")
    os.makedirs(out, exist_ok=True)
    parts = {
        "panel_upper": panel(SPLIT_Z, H),
        "panel_lower": panel(0, SPLIT_Z),
        "case_upper": case(SPLIT_Z, H),
        "case_lower": case(0, SPLIT_Z),
        "stand": stand(),
    }
    meshes = [
        (parts["panel_upper"], "#dedede"), (parts["panel_lower"], "#d7d7d7"),
        (parts["case_upper"], "#cfcfcf"), (parts["case_lower"], "#c8c8c8"),
        (parts["stand"], "#bdbdbd"),
    ]
    petg, tpu = knob_petg(), knob_tpu()
    cols = ["#e74c3c", "#e67e22", "#f1c40f", "#2ecc71",
            "#1abc9c", "#3498db", "#9b59b6", "#e84393"]
    for i, z in enumerate(ROW_Z):
        for j, x in enumerate(COL_X):
            idx = i * 2 + j
            for m, c in ((petg, "#dfeef5"), (tpu, "#30343a")):
                q = m.copy().apply_translation((x, -1.5, z))
                meshes.append((q, c))
            led = cz(2.6, 1.0, x, -15.2, z - 8.5, 24)
            meshes.append((led, cols[idx]))
    render(meshes, os.path.join(out, "assembled.png"),
           yaw=-18, pitch=6, size=(900, 1500), ss=1.5)
    render(meshes, os.path.join(out, "front.png"),
           yaw=0, pitch=0, size=(900, 1500), ss=1.5)
    print("renders ->", out)


if __name__ == "__main__":
    main()
    render_all()
