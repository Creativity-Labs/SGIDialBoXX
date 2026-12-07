#!/usr/bin/env python3
"""Parametric enclosure for the SGI dial box.

Layout: 2 rows x 4 columns of knobs (8 dials).
Knob: two printed parts
  knob_petg  translucent PETG body, light guide, set screw on the D-shaft
  knob_tpu   soft TPU cap, press-fit on the PETG body (the part you touch)

The WS2812B sits on the lid *inside* each knob, so the light enters the
PETG body and escapes through the visible skirt band under the TPU cap.

Parts
  body_left / body_right   wedge tub, dovetail at the split
  lid_left  / lid_right    panel with 8 encoder holes and a rib grid
  knob_petg                x8
  knob_tpu                 x8
  fit_test                 tolerance coupon

    python3 build_enclosure.py               # ESP32
    python3 build_enclosure.py --board mega  # Mega 2560 (deeper body)

Requires: trimesh, manifold3d, shapely, numpy, pillow.
"""

from __future__ import annotations

import argparse
import colorsys
import math
import os
from dataclasses import dataclass

import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.transformations import rotation_matrix, translation_matrix


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------
@dataclass
class P:
    layout: str = "esp32"     # "esp32" or "mega"
    W: float = 180.0          # 4 columns x 32 mm + 2 x 42 mm margins
    D: float = 85.0           # depth
    HF: float = 40.0          # wall height at the front
    TILT_DEG: float = 15.0
    T: float = 2.4
    CHAMFER: float = 8.0

    COLS: int = 4
    ROWS: int = 2
    PITCH: float = 32.0
    HOLE_D: float = 7.5

    # PETG knob body
    KNOB_OD: float = 28.0
    KNOB_H: float = 14.0
    HUB_OD: float = 12.0
    CAVITY_D: float = 23.0
    D_SHAFT: float = 6.1
    LED_OFFSET: float = 8.5   # LED radius inside the knob, +Y local

    # TPU cap
    TPU_OD: float = 30.0
    TPU_H: float = 6.5
    TPU_RECESS_D: float = 28.2
    TPU_RECESS_H: float = 3.9   # 0.1 mm interference: the cap presses the PETG top

    LID_T: float = 3.0
    RIB_W: float = 6.4
    RIB_H: float = 4.0
    RIB_LEN: float = 60.0
    RIB_LEN_X: float = 124.0

    BOSS: float = 8.0
    INSERT_D: float = 4.2
    SCREW_D: float = 3.4
    CSK_D: float = 6.6

    DB9_X: float = 95.0
    DB9_Z: float = 31.0
    DB9_CUT_W: float = 17.0
    DB9_CUT_H: float = 9.8
    DB9_HOLE_DX: float = 12.7

    USB_X: float = 34.0
    USB_Z: float = 5.5
    USB_W: float = 14.0
    USB_H: float = 7.0

    MAX_X: float = 135.0
    MAX_Y: float = 48.0

    @property
    def theta(self) -> float:
        return math.radians(self.TILT_DEG)

    @property
    def HB(self) -> float:
        return self.HF + self.D * math.tan(self.theta)

    @property
    def L(self) -> float:
        """Length of the sloped panel (lid local Y)."""
        return self.D / math.cos(self.theta)


P_ESP32 = P()
P_MEGA = P(D=125.0, HF=45.0, layout="mega",
           USB_X=42.0, USB_Z=14.0, USB_W=42.0, USB_H=16.0,
           MAX_X=145.0, MAX_Y=48.0)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def chamfered_rect(w: float, d: float, c: float):
    return [(c, 0), (w - c, 0), (w, c), (w, d - c),
            (w - c, d), (c, d), (0, d - c), (0, c)]


def prism(points, z0: float, height: float) -> trimesh.Trimesh:
    m = trimesh.creation.extrude_polygon(Polygon(points), height)
    m.apply_translation((0, 0, z0))
    return m


def box_at(sx, sy, sz, cx, cy, cz) -> trimesh.Trimesh:
    return trimesh.creation.box(extents=(sx, sy, sz)).apply_translation((cx, cy, cz))


def cyl_z(r, h, cx, cy, cz, sections=64) -> trimesh.Trimesh:
    return trimesh.creation.cylinder(
        radius=r, height=h, sections=sections).apply_translation((cx, cy, cz))


def cyl_y(r, h, cx, cy, cz, sections=48) -> trimesh.Trimesh:
    m = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    m.apply_transform(rotation_matrix(math.pi / 2, [1, 0, 0]))
    return m.apply_translation((cx, cy, cz))


def cyl_x(r, h, cx, cy, cz, sections=48) -> trimesh.Trimesh:
    m = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    m.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
    return m.apply_translation((cx, cy, cz))


def diff(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.difference(list(meshes), engine="manifold")


def union(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.union(list(meshes), engine="manifold")


def inter(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.intersection(list(meshes), engine="manifold")


def rim_z(p: P, y: float) -> float:
    return p.HF + y * math.tan(p.theta)


def knob_positions(p: P):
    """8 knob centres in lid-local coordinates (row-major: 4 + 4)."""
    span = (p.COLS - 1) * p.PITCH
    x0 = (p.W - span) / 2
    dy = (p.PITCH / 2) / math.cos(p.theta)
    ys = [p.L / 2 - dy, p.L / 2 + dy]
    return [(x0 + i * p.PITCH, y) for y in ys for i in range(p.COLS)]


def boss_positions(p: P):
    """Four lid screws in the corners, away from the internal bays."""
    x0, y0 = 10.0, 10.0
    return [(x0, y0), (p.W - x0, y0),
            (x0, p.D - y0), (p.W - x0, p.D - y0)]


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------
def build_body(p: P) -> trimesh.Trimesh:
    outer = prism(chamfered_rect(p.W, p.D, p.CHAMFER), 0, p.HB + 5)

    hs = trimesh.creation.box(extents=(4 * p.W, 4 * p.D, 4 * p.HB))
    hs.apply_translation((0, 0, -2 * p.HB))
    hs.apply_transform(rotation_matrix(p.theta, [1, 0, 0]))
    hs.apply_translation((0, 0, p.HF))
    body = inter(outer, hs)

    c_in = p.CHAMFER - p.T * (2.0 - math.sqrt(2.0))
    inner = chamfered_rect(p.W - 2 * p.T, p.D - 2 * p.T, c_in)
    inner = [(x + p.T, y + p.T) for x, y in inner]
    body = diff(body, prism(inner, p.T, p.HB + 20))

    # corner bosses for the lid screws
    bosses, holes = [], []
    for x, y in boss_positions(p):
        top = rim_z(p, y) - 1.5
        bosses.append(box_at(p.BOSS, p.BOSS, top - p.T, x, y, (top + p.T) / 2))
        holes.append(cyl_z(p.INSERT_D / 2, 8.0, x, y, top - 4.0))
    body = union(body, *bosses)
    body = diff(body, *holes)

    if p.layout == "esp32":
        # DevKitC cradle (no mounting holes on that board)
        bx, by = 34.0, 56.0
        frame = union(
            box_at(2.0, 54.0, 1.4, bx - 15.3, by, p.T + 0.7),
            box_at(2.0, 54.0, 1.4, bx + 15.3, by, p.T + 0.7),
            box_at(32.0, 2.0, 1.4, bx, by - 26.0, p.T + 0.7),
        )
        body = union(body, frame)
        body = diff(body,
                    box_at(4.0, 3.0, 6.0, bx - 18.6, by, p.T / 2),
                    box_at(4.0, 3.0, 6.0, bx + 18.6, by, p.T / 2))

        pcf_x, pcf_y = 70.0, 52.0
        frame3 = diff(box_at(30.0, 22.0, 2.0, pcf_x, pcf_y, p.T + 1.0),
                      box_at(26.0, 18.1, 2.2, pcf_x, pcf_y, p.T + 1.0))
        body = union(body, frame3)
    else:
        # Mega 2560: four M3 standoffs, USB edge 11 mm from the back wall
        mega_holes = [(18.54, 98.76), (66.80, 98.76),
                      (66.80, 23.83), (18.54, 17.48)]
        body = union(body, *[cyl_z(3.5, 6.0, x, y, p.T + 3.0) for x, y in mega_holes])
        body = diff(body, *[cyl_z(1.4, 6.0, x, y, p.T + 3.0) for x, y in mega_holes])

    # MAX3232 / perfboard bay
    frame2 = diff(box_at(56.0, 42.0, 2.0, p.MAX_X, p.MAX_Y, p.T + 1.0),
                  box_at(52.0, 38.1, 2.2, p.MAX_X, p.MAX_Y, p.T + 1.0))
    body = union(body, frame2)

    # DE-9
    body = diff(body,
                box_at(p.DB9_CUT_W, 8.0, p.DB9_CUT_H, p.DB9_X, p.D, p.DB9_Z),
                cyl_y(1.6, 8.0, p.DB9_X - p.DB9_HOLE_DX, p.D, p.DB9_Z),
                cyl_y(1.6, 8.0, p.DB9_X + p.DB9_HOLE_DX, p.D, p.DB9_Z))

    # USB / USB + power jack
    body = diff(body, box_at(p.USB_W, 8.0, p.USB_H, p.USB_X, p.D, p.USB_Z))

    # vents on the back wall
    for x in (70.0, 78.0, 86.0):
        body = diff(body, box_at(3.0, 8.0, 18.0, x, p.D, 49.0 if p.layout == "esp32" else 55.0))

    return body


# ---------------------------------------------------------------------------
# Lid
# ---------------------------------------------------------------------------
def build_lid(p: P) -> trimesh.Trimesh:
    lid = prism(chamfered_rect(p.W, p.L, p.CHAMFER), 0, p.LID_T)

    for x, y in knob_positions(p):
        lid = diff(lid, cyl_z(p.HOLE_D / 2, 9.0, x, y, p.LID_T / 2))
        # shallow pocket that centres the WS2812B under the knob
        lid = diff(lid, cyl_z(2.9, 1.0, x, y + p.LED_OFFSET, p.LID_T - 0.5))

    for xg, yg in boss_positions(p):
        cx, cy = xg, yg / math.cos(p.theta)
        csk = trimesh.creation.cone(radius=p.CSK_D / 2, height=1.7)
        csk.apply_transform(rotation_matrix(math.pi, [1, 0, 0]))
        csk.apply_translation((cx, cy, p.LID_T))
        lid = diff(lid,
                   cyl_z(p.SCREW_D / 2, 9.0, cx, cy, p.LID_T / 2),
                   csk)

    ribs = []
    xs = sorted({x for x, _ in knob_positions(p)})
    for i in range(len(xs) - 1):
        cx = (xs[i] + xs[i + 1]) / 2
        ribs.append(box_at(p.RIB_W, p.RIB_LEN, p.RIB_H, cx, p.L / 2, -p.RIB_H / 2))
    ribs.append(box_at(p.RIB_LEN_X, p.RIB_W, p.RIB_H, p.W / 2, p.L / 2, -p.RIB_H / 2))

    return union(lid, *ribs)


def lid_print_transform(p: P) -> np.ndarray:
    return translation_matrix((0, 0, p.LID_T)) @ rotation_matrix(math.pi, [1, 0, 0])


# ---------------------------------------------------------------------------
# Knob: PETG light guide + TPU cap
# ---------------------------------------------------------------------------
def d_hole_polygon(r: float = 3.15, flat_y: float = 2.6, n: int = 64):
    a = math.asin(flat_y / r)
    return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, -a, n)]


def build_knob_petg(p: P) -> trimesh.Trimesh:
    """Assembly coords: hub base at z = 0, top at z = KNOB_H.

    The skirt starts 1.4 mm above the lid, so the LED wires can pass
    underneath; the LED itself sits inside the annular cavity.
    """
    z_skirt = 1.4
    body = cyl_z(p.KNOB_OD / 2, p.KNOB_H - z_skirt, 0, 0,
                 (p.KNOB_H + z_skirt) / 2, sections=96)
    hub = cyl_z(p.HUB_OD / 2, p.KNOB_H, 0, 0, p.KNOB_H / 2, sections=64)
    knob = union(body, hub)

    # annular cavity between hub and skirt, open at the bottom
    cavity = diff(cyl_z(p.CAVITY_D / 2, p.KNOB_H - z_skirt, 0, 0,
                        (p.KNOB_H + z_skirt) / 2),
                  cyl_z(p.HUB_OD / 2 + 0.1, p.KNOB_H + 2, 0, 0, p.KNOB_H / 2))
    knob = diff(knob, cavity)

    # D-shaft bore
    knob = diff(knob, prism(d_hole_polygon(), -1.0, p.KNOB_H + 2.0))

    # counterbore that clears the M7 bushing, so the knob can travel down
    # and push the encoder shaft (~0.5 mm) instead of resting on the panel
    knob = diff(knob, cyl_z(4.3, 4.7, 0, 0, 2.3))

    # M3 grub screw ABOVE the counterbore, pressing on the shaft
    knob = diff(knob, cyl_y(1.25, p.KNOB_OD + 10.0, 0, 0, 6.5))

    return knob


def build_knob_tpu(p: P) -> trimesh.Trimesh:
    """Assembly coords: cap bottom at z = 10 (top of the PETG skirt)."""
    z0 = 10.0
    outer = trimesh.creation.cylinder(radius=p.TPU_OD / 2, height=p.TPU_H,
                                      sections=24)          # 24-gon grip
    outer.apply_translation((0, 0, z0 + p.TPU_H / 2))
    recess = cyl_z(p.TPU_RECESS_D / 2, p.TPU_RECESS_H + 0.2,
                   0, 0, z0 + p.TPU_RECESS_H / 2 - 0.1)
    return diff(outer, recess)


def knob_petg_print_transform(p: P) -> np.ndarray:
    """Flip so the solid top plate is on the bed."""
    return translation_matrix((0, 0, p.KNOB_H)) @ rotation_matrix(math.pi, [1, 0, 0])


def knob_tpu_print_transform(p: P) -> np.ndarray:
    """Flip so the cap top is on the bed and the recess opens upwards."""
    return translation_matrix((0, 0, p.TPU_H + 10.0)) @ rotation_matrix(math.pi, [1, 0, 0])


# ---------------------------------------------------------------------------
# Fit coupon
# ---------------------------------------------------------------------------
def build_fit_test(p: P) -> trimesh.Trimesh:
    m = box_at(40.0, 30.0, 5.0, 20.0, 15.0, 2.5)
    m = diff(m, cyl_z(p.HOLE_D / 2, 7.0, 11.0, 15.0, 2.5),
             cyl_z(p.INSERT_D / 2, 7.0, 29.0, 15.0, 2.5))
    return m


# ---------------------------------------------------------------------------
# Split / dovetail
# ---------------------------------------------------------------------------
def cut_half(mesh, x0, x1, p: P) -> trimesh.Trimesh:
    box = box_at(x1 - x0, 4 * p.D, 4 * p.HB,
                 (x0 + x1) / 2, p.D / 2, p.HB / 2)
    return inter(mesh, box)


def dovetail(x0, x1, yc, w0, w1, z0, z1) -> trimesh.Trimesh:
    pts = [(x0, yc - w0 / 2), (x1, yc - w1 / 2),
           (x1, yc + w1 / 2), (x0, yc + w0 / 2)]
    return prism(pts, z0, z1 - z0)


def body_halves(p: P, body):
    left = cut_half(body, -50, p.W / 2, p)
    right = cut_half(body, p.W / 2, p.W + 50, p)

    left = union(left, dovetail(p.W / 2 - 3, p.W / 2 + 10, 42.0,
                                8.0, 11.0, p.T, 22.0))
    right = union(right, box_at(12.0, 20.0, 21.6,
                                p.W / 2 + 6.0, 42.0, p.T + 10.8))
    right = diff(right, dovetail(p.W / 2 - 3.2, p.W / 2 + 10.4, 42.0,
                                 8.5, 11.5, p.T - 0.2, 24.2))

    notch = box_at(14.0, 10.0, 12.0, p.W / 2, p.D * 0.78, p.T + 6.0)
    return diff(left, notch), diff(right, notch)


def lid_halves(p: P, lid):
    left = cut_half(lid, -50, p.W / 2, p)
    right = cut_half(lid, p.W / 2, p.W + 50, p)
    for yc in (10.0, p.L - 10.0):
        pin = cyl_x(1.0, 10.0, p.W / 2, yc, 1.5)
        hole = cyl_x(1.2, 10.0, p.W / 2 + 2.0, yc, 1.5)
        left = union(left, pin)
        right = diff(right, hole)
    return left, right


# ---------------------------------------------------------------------------
# Assembly / renders
# ---------------------------------------------------------------------------
def lid_assembly_matrix(p: P) -> np.ndarray:
    return translation_matrix((0, 0, p.HF)) @ rotation_matrix(p.theta, [1, 0, 0])


def lid_assembly(p: P, lid):
    m = lid.copy()
    m.apply_transform(lid_assembly_matrix(p))
    return m


def build_assembly(p: P, body_l, body_r, lid_l, lid_r,
                   petg, tpu, exploded=False):
    T = lid_assembly_matrix(p)
    out = [(body_l, "#d8d2c2"), (body_r, "#d8d2c2")]

    for lid in (lid_l, lid_r):
        m = lid.copy()
        m.apply_transform(T)
        if exploded:
            m.apply_translation((0, 0, 75))
        out.append((m, "#c9c1ae"))

    for i, (x, y) in enumerate(knob_positions(p)):
        # translucent PETG body
        k = petg.copy()
        k.apply_transform(T @ translation_matrix((x, y, p.LID_T)))
        if exploded:
            k.apply_translation((0, 0, 130))
        out.append((k, "#dfe9ee"))

        # glowing band (render only, stands for the light in the PETG skirt)
        r, g, b = colorsys.hsv_to_rgb(i / 8.0, 0.85, 1.0)
        band = diff(cyl_z(14.15, 4.0, x, y, p.LID_T + 8.0),
                    cyl_z(13.95, 4.2, x, y, p.LID_T + 8.0))
        band.apply_transform(T)
        if exploded:
            band.apply_translation((0, 0, 130))
        out.append((band, "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))))

        # TPU cap
        c = tpu.copy()
        c.apply_transform(T @ translation_matrix((x, y, p.LID_T)))
        if exploded:
            c.apply_translation((0, 0, 150))
        out.append((c, "#2f3438"))

        # WS2812B inside the knob, on the lid
        led = cyl_z(2.6, 5.0, x, y + p.LED_OFFSET, p.LID_T + 2.5, sections=24)
        led.apply_transform(T)
        if exploded:
            led.apply_translation((0, 0, 75))
        out.append((led, "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))))

    return out


def render(meshes, path, yaw=-28.0, pitch=24.0, size=(1500, 900), ss=1.5):
    from PIL import Image, ImageColor

    a, b = math.radians(yaw), math.radians(pitch)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)

    def project(v):
        x1 = v[:, 0] * ca - v[:, 1] * sa
        y1 = v[:, 0] * sa + v[:, 1] * ca
        z1 = v[:, 2]
        return np.stack([x1, -(z1 * cb + y1 * sb), y1 * cb - z1 * sb], axis=1)

    tris, norms, cols = [], [], []
    for mesh, color in meshes:
        pv = project(mesh.vertices)
        f = mesh.faces
        t = pv[f]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        tris.append(t)
        norms.append(n)
        cols.append(np.tile(np.array(ImageColor.getrgb(color)) / 255.0, (len(f), 1)))

    t = np.vstack(tris)
    n = np.vstack(norms)
    c = np.vstack(cols)

    Wp, Hp = int(size[0] * ss), int(size[1] * ss)
    xy = t[:, :, :2]
    lo = xy.reshape(-1, 2).min(axis=0)
    hi = xy.reshape(-1, 2).max(axis=0)
    scale = min(Wp * 0.90 / (hi[0] - lo[0]), Hp * 0.86 / (hi[1] - lo[1]))
    off = np.array([Wp / 2, Hp / 2]) - (lo + hi) / 2 * scale
    scr = xy * scale + off
    depth = t[:, :, 2]

    img = np.ones((Hp, Wp, 3), dtype=np.float32)
    zbuf = np.full((Hp, Wp), np.inf, dtype=np.float32)

    light = np.array([-0.40, -0.55, 0.73])
    light /= np.linalg.norm(light)
    lam = np.clip(np.abs(n @ light), 0, 1)
    shade = 0.42 + 0.58 * lam

    for i in range(len(t)):
        x0 = max(int(np.floor(scr[i, :, 0].min())), 0)
        x1 = min(int(np.ceil(scr[i, :, 0].max())) + 1, Wp)
        y0 = max(int(np.floor(scr[i, :, 1].min())), 0)
        y1 = min(int(np.ceil(scr[i, :, 1].max())) + 1, Hp)
        if x1 <= x0 or y1 <= y0:
            continue

        xs = np.arange(x0, x1, dtype=np.float32)
        ys = np.arange(y0, y1, dtype=np.float32)
        X, Y = np.meshgrid(xs + 0.5, ys + 0.5)
        (ax, ay), (bx, by), (cx, cy) = scr[i]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
        if not inside.any():
            continue
        z = w0 * depth[i, 0] + w1 * depth[i, 1] + w2 * depth[i, 2]
        mask = inside & (z < zbuf[y0:y1, x0:x1])
        if not mask.any():
            continue
        zbuf[y0:y1, x0:x1][mask] = z[mask]
        img[y0:y1, x0:x1][mask] = c[i] * shade[i]

    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    out.resize(size, Image.LANCZOS).save(path)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stl-only", action="store_true")
    ap.add_argument("--board", choices=("esp32", "mega"), default="esp32")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    p = P_ESP32 if args.board == "esp32" else P_MEGA
    suffix = "" if args.board == "esp32" else "_mega"
    here = os.path.dirname(os.path.abspath(__file__))
    stl_dir = os.path.abspath(args.out or os.path.join(here, "stl" + suffix))
    os.makedirs(stl_dir, exist_ok=True)

    body = build_body(p)
    lid = build_lid(p)
    body_l, body_r = body_halves(p, body)
    lid_l, lid_r = lid_halves(p, lid)
    petg = build_knob_petg(p)
    tpu = build_knob_tpu(p)
    fit = build_fit_test(p)

    parts = (("body_left", body_l), ("body_right", body_r),
             ("lid_left", lid_l), ("lid_right", lid_r),
             ("knob_petg", petg), ("knob_tpu", tpu), ("fit", fit))
    for name, m in parts:
        b = m.bounds
        print(f"{name:10s} watertight={m.is_watertight} "
              f"vol={m.volume / 1000:7.1f} cm3  tris={len(m.faces):6d}  "
              f"bbox={b[1][0]-b[0][0]:.1f}x{b[1][1]-b[0][1]:.1f}x{b[1][2]-b[0][2]:.1f}")

    lid_lp = lid_l.copy()
    lid_lp.apply_transform(lid_print_transform(p))
    lid_rp = lid_r.copy()
    lid_rp.apply_transform(lid_print_transform(p))
    petg_p = petg.copy()
    petg_p.apply_transform(knob_petg_print_transform(p))
    tpu_p = tpu.copy()
    tpu_p.apply_transform(knob_tpu_print_transform(p))

    for name, m in (("body_left", body_l), ("body_right", body_r),
                    ("lid_left", lid_lp), ("lid_right", lid_rp),
                    ("knob_petg", petg_p), ("knob_tpu", tpu_p),
                    ("fit_test", fit)):
        m.export(os.path.join(stl_dir, f"{name}.stl"))

    if not args.stl_only:
        renders = os.path.join(here, "renders" + suffix)
        os.makedirs(renders, exist_ok=True)
        render(build_assembly(p, body_l, body_r, lid_l, lid_r, petg, tpu),
               os.path.join(renders, "assembled.png"), yaw=-24, pitch=40)
        render(build_assembly(p, body_l, body_r, lid_l, lid_r, petg, tpu, True),
               os.path.join(renders, "exploded.png"), yaw=-26, pitch=38)
        render([(body_l, "#d8d2c2"), (body_r, "#d8d2c2"),
                (lid_assembly(p, lid_l), "#c9c1ae"),
                (lid_assembly(p, lid_r), "#c9c1ae")],
               os.path.join(renders, "connectors.png"), yaw=152, pitch=22)
        render([(body_l, "#d8d2c2"), (body_r, "#d8d2c2")],
               os.path.join(renders, "interior.png"), yaw=-12, pitch=62)
        print("renders ->", renders)

    print("STL ->", stl_dir)


if __name__ == "__main__":
    main()
