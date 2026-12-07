#!/usr/bin/env python3
"""Parametric enclosure for the SGI dial box (6x KY-040 + ESP32).

Printable parts
  body  - wedge tub, open sloped top, 4 internal bosses for M3 inserts,
          DE-9 and USB cut-outs on the back wall
  lid   - sloped front panel with 6 encoder holes, anti-rotation ribs,
          4 countersunk screws
  knob  - 28 mm knob for a 6 mm D-shaft, M3 grub screw, pointer

All dimensions come from PARAMS. Units: millimetres.

    python3 build_enclosure.py             # STL + PNG renders
    python3 build_enclosure.py --stl-only

Requires: trimesh, manifold3d, shapely, numpy, pillow
(see requirements-cad.txt).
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
    layout: str = "esp32"     # "esp32" (DevKitC) or "mega" (Mega 2560)
    W: float = 264.0          # width: 8 knobs x 32 mm + 2 x 20 mm margins
    D: float = 85.0           # depth
    HF: float = 40.0          # wall height at the front
    TILT_DEG: float = 15.0    # panel tilt
    T: float = 2.4            # wall and bottom thickness
    CHAMFER: float = 8.0      # vertical corner chamfer

    N: int = 8
    PITCH: float = 32.0
    HOLE_D: float = 7.5
    KNOB_D: float = 28.0
    KNOB_H: float = 15.0

    LID_T: float = 3.0
    RIB_W: float = 6.4        # 32 mm pitch - 25 mm PCB = 7 mm gap
    RIB_H: float = 4.0
    RIB_LEN: float = 50.0

    BOSS: float = 8.0
    INSERT_D: float = 4.2     # M3 heat-set insert
    SCREW_D: float = 3.4      # M3 clearance
    CSK_D: float = 6.6        # M3 countersink

    DB9_X: float = 100.0
    DB9_Z: float = 31.0
    DB9_CUT_W: float = 17.0   # clears the D shell only
    DB9_CUT_H: float = 9.8
    DB9_HOLE_DX: float = 12.7
    USB_X: float = 34.0
    USB_Z: float = 5.5
    USB_W: float = 14.0
    USB_H: float = 7.0

    MAX_X: float = 167.0      # MAX3232 perfboard bay centre
    MAX_Y: float = 50.0
    LED_Y_OFFSET: float = -20.0  # LED row, in front of the knobs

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
         USB_X=36.0, USB_Z=14.0, USB_W=42.0, USB_H=16.0,
         MAX_X=205.0, MAX_Y=40.0)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def chamfered_rect(w: float, d: float, c: float) -> list[tuple[float, float]]:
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


def diff(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.difference(list(meshes), engine="manifold")


def union(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.union(list(meshes), engine="manifold")


def inter(*meshes) -> trimesh.Trimesh:
    return trimesh.boolean.intersection(list(meshes), engine="manifold")


def rim_z(p: P, y: float) -> float:
    return p.HF + y * math.tan(p.theta)


def knob_xs(p: P) -> list[float]:
    span = (p.N - 1) * p.PITCH
    x0 = (p.W - span) / 2
    return [x0 + i * p.PITCH for i in range(p.N)]


def boss_positions(p: P):
    """(x, y) of the four lid screws / internal bosses."""
    yf = p.T + p.BOSS / 2
    yb = p.D - p.T - p.BOSS / 2
    return [(p.W / 4, yf), (3 * p.W / 4, yf),
            (p.W / 4, yb), (3 * p.W / 4, yb)]


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------
def build_body(p: P) -> trimesh.Trimesh:
    outer = prism(chamfered_rect(p.W, p.D, p.CHAMFER), 0, p.HB + 5)

    # keep the half-space below the sloped rim
    hs = trimesh.creation.box(extents=(4 * p.W, 4 * p.D, 4 * p.HB))
    hs.apply_translation((0, 0, -2 * p.HB))
    hs.apply_transform(rotation_matrix(p.theta, [1, 0, 0]))
    hs.apply_translation((0, 0, p.HF))
    body = inter(outer, hs)

    # open the top: chamfered inner cavity, so the wall stays 2.4 mm at the corners
    c_in = p.CHAMFER - p.T * (2.0 - math.sqrt(2.0))
    inner = chamfered_rect(p.W - 2 * p.T, p.D - 2 * p.T, c_in)
    inner = [(x + p.T, y + p.T) for x, y in inner]
    body = diff(body, prism(inner, p.T, p.HB + 20))

    # internal bosses against the front/back walls
    bosses, holes = [], []
    for x, y in boss_positions(p):
        top = rim_z(p, y) - 1.5
        bosses.append(box_at(p.BOSS, p.BOSS, top - p.T, x, y, (top + p.T) / 2))
        holes.append(cyl_z(p.INSERT_D / 2, 8.0, x, y, top - 4.0))
    body = union(body, *bosses)
    body = diff(body, *holes)

    if p.layout == "esp32":
        # DevKitC cradle: the board has no mounting holes, so it sits between
        # three low walls (back side open for the USB) and can be held with a tie.
        bx, by = p.USB_X, 56.0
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
        # Arduino Mega 2560: 4 M3 standoffs.
        mega_holes = [(12.54, 102.76), (60.80, 102.76),
                      (60.80, 27.83),  (12.54, 21.48)]
        stand = [cyl_z(3.5, 6.0, x, y, p.T + 3.0) for x, y in mega_holes]
        body = union(body, *stand)
        body = diff(body, *[cyl_z(1.4, 6.0, x, y, p.T + 3.0) for x, y in mega_holes])

    # MAX3232 / perfboard bay
    frame2 = diff(box_at(56.0, 42.0, 2.0, p.MAX_X, p.MAX_Y, p.T + 1.0),
                  box_at(52.0, 38.1, 2.2, p.MAX_X, p.MAX_Y, p.T + 1.0))
    body = union(body, frame2)

    # DE-9: D-shell cut-out + flange holes at +/-12.7 mm
    body = diff(body,
                box_at(p.DB9_CUT_W, 8.0, p.DB9_CUT_H, p.DB9_X, p.D, p.DB9_Z),
                cyl_y(1.6, 8.0, p.DB9_X - p.DB9_HOLE_DX, p.D, p.DB9_Z),
                cyl_y(1.6, 8.0, p.DB9_X + p.DB9_HOLE_DX, p.D, p.DB9_Z))

    # USB
    body = diff(body, box_at(p.USB_W, 8.0, p.USB_H, p.USB_X, p.D, p.USB_Z))

    # vents on the back wall
    for x in (86.0, 96.0, 106.0):
        body = diff(body, box_at(3.0, 8.0, 18.0, x, p.D, 49.0))

    return body


# ---------------------------------------------------------------------------
# Lid (assembly coordinates: exterior at z = LID_T, ribs below z = 0)
# ---------------------------------------------------------------------------
def build_lid(p: P) -> trimesh.Trimesh:
    lid = prism(chamfered_rect(p.W, p.L, p.CHAMFER), 0, p.LID_T)

    for x in knob_xs(p):
        lid = diff(lid, cyl_z(p.HOLE_D / 2, 9.0, x, p.L / 2, p.LID_T / 2))
        lid = diff(lid, cyl_z(2.6, 9.0, x, p.L / 2 + p.LED_Y_OFFSET, p.LID_T / 2))

    for xg, yg in boss_positions(p):
        cx, cy = xg, yg / math.cos(p.theta)
        csk = trimesh.creation.cone(radius=p.CSK_D / 2, height=1.7)
        csk.apply_transform(rotation_matrix(math.pi, [1, 0, 0]))
        csk.apply_translation((cx, cy, p.LID_T))
        lid = diff(lid,
                   cyl_z(p.SCREW_D / 2, 9.0, cx, cy, p.LID_T / 2),
                   csk)

    ribs = []
    xs = knob_xs(p)
    for i in range(p.N - 1):
        cx = (xs[i] + xs[i + 1]) / 2
        ribs.append(box_at(p.RIB_W, p.RIB_LEN, p.RIB_H, cx, p.L / 2, -p.RIB_H / 2))

    return union(lid, *ribs)


def lid_print_transform(p: P) -> np.ndarray:
    """Assembly -> print: exterior face on the bed, ribs pointing up."""
    return translation_matrix((0, 0, p.LID_T)) @ rotation_matrix(math.pi, [1, 0, 0])


# ---------------------------------------------------------------------------
# Knob
# ---------------------------------------------------------------------------
def d_hole_polygon(r: float = 3.2, flat_y: float = 2.6, n: int = 64):
    """Circle with a chord at y = flat_y (clearance for a 6 mm D-shaft)."""
    a = math.asin(flat_y / r)
    return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, -a, n)]


def build_knob(p: P) -> trimesh.Trimesh:
    knob = trimesh.creation.cylinder(radius=p.KNOB_D / 2, height=p.KNOB_H, sections=96)
    knob = diff(knob, prism(d_hole_polygon(), -1.0, p.KNOB_H + 2.0))
    knob = diff(knob, cyl_y(1.35, 12.0, 0.0, 8.0, p.KNOB_H / 2))
    knob = diff(knob, box_at(2.6, 9.0, 0.9, 0.0, 9.0, p.KNOB_H - 0.25))
    return knob


# ---------------------------------------------------------------------------
# Fit-test coupon
# ---------------------------------------------------------------------------
def build_fit_test(p: P) -> trimesh.Trimesh:
    """40 x 30 x 5 coupon: one encoder hole, one M3 insert hole."""
    m = box_at(40.0, 30.0, 5.0, 20.0, 15.0, 2.5)
    m = diff(m, cyl_z(p.HOLE_D / 2, 7.0, 11.0, 15.0, 2.5),
             cyl_z(p.INSERT_D / 2, 7.0, 29.0, 15.0, 2.5))
    return m


# ---------------------------------------------------------------------------
# Assembly & renders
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
    """Cut the body at mid-width and add a vertical dovetail at the seam."""
    left = cut_half(body, -50, p.W / 2, p)
    right = cut_half(body, p.W / 2, p.W + 50, p)

    left = union(left, dovetail(p.W / 2 - 3, p.W / 2 + 10, 42.0,
                                8.0, 11.0, p.T, 22.0))
    right = union(right, box_at(12.0, 20.0, 21.6,
                                p.W / 2 + 6.0, 42.0, p.T + 10.8))
    right = diff(right, dovetail(p.W / 2 - 3.2, p.W / 2 + 10.4, 42.0,
                                 8.5, 11.5, p.T - 0.2, 24.2))

    # cable pass-through at the bottom of the seam
    notch = box_at(14.0, 10.0, 12.0, p.W / 2, p.D * 0.78, p.T + 6.0)
    return diff(left, notch), diff(right, notch)


def cyl_x(r, h, cx, cy, cz, sections=32):
    m = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    m.apply_transform(rotation_matrix(math.pi / 2, [0, 1, 0]))
    return m.apply_translation((cx, cy, cz))


def lid_halves(p: P, lid):
    """Cut the lid at mid-width and add two hidden alignment pins."""
    left = cut_half(lid, -50, p.W / 2, p)
    right = cut_half(lid, p.W / 2, p.W + 50, p)
    for yc in (10.0, 78.0):
        pin = cyl_x(1.0, 10.0, p.W / 2, yc, 1.5)
        hole = cyl_x(1.2, 10.0, p.W / 2 + 2.0, yc, 1.5)
        left = union(left, pin)
        right = diff(right, hole)
    return left, right


def lid_assembly_matrix(p: P) -> np.ndarray:
    return translation_matrix((0, 0, p.HF)) @ rotation_matrix(p.theta, [1, 0, 0])


def lid_assembly(p: P, lid):
    m = lid.copy()
    m.apply_transform(lid_assembly_matrix(p))
    return m


def build_assembly(p: P, bodies, lids, knob, exploded=False):
    T = lid_assembly_matrix(p)
    out = [(m, "#d8d2c2") for m in bodies]

    for lid in lids:
        lid_a = lid.copy()
        lid_a.apply_transform(T)
        if exploded:
            lid_a.apply_translation((0, 0, 75))
        out.append((lid_a, "#c9c1ae"))

    for i, x in enumerate(knob_xs(p)):
        k = knob.copy()
        local = translation_matrix((x, p.L / 2, p.LID_T + 0.4))
        k.apply_transform(T @ local)
        if exploded:
            k.apply_translation((0, 0, 120))
        out.append((k, "#4a5058"))

        led = trimesh.creation.cylinder(radius=2.4, height=1.2, sections=32)
        local = translation_matrix((x, p.L / 2 + p.LED_Y_OFFSET, p.LID_T + 0.6))
        led.apply_transform(T @ local)
        if exploded:
            led.apply_translation((0, 0, 75))
        r, g, b = colorsys.hsv_to_rgb(i / p.N, 0.85, 1.0)
        out.append((led, "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))))
    return out


def render(meshes, path, yaw=-28.0, pitch=24.0, size=(1500, 900), ss=1.5):
    """Orthographic software renderer with a z-buffer (PIL output)."""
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

    # no back-face culling: the z-buffer is authoritative (robust to
    # meshes whose cap normals were flipped by a boolean operation)
    keep = np.ones(len(n), dtype=bool)
    t, n, c = t[keep], n[keep], c[keep]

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
    knob = build_knob(p)
    fit = build_fit_test(p)

    parts = (("body_left", body_l), ("body_right", body_r),
             ("lid_left", lid_l), ("lid_right", lid_r),
             ("knob", knob), ("fit", fit))
    for name, m in parts:
        b = m.bounds
        print(f"{name:10s} watertight={m.is_watertight} "
              f"vol={m.volume / 1000:7.1f} cm3  tris={len(m.faces):6d}  "
              f"bbox={b[1][0]-b[0][0]:.1f}x{b[1][1]-b[0][1]:.1f}x{b[1][2]-b[0][2]:.1f}")

    lid_lp = lid_l.copy()
    lid_lp.apply_transform(lid_print_transform(p))
    lid_rp = lid_r.copy()
    lid_rp.apply_transform(lid_print_transform(p))

    for name, m in (("body_left", body_l), ("body_right", body_r),
                    ("lid_left", lid_lp), ("lid_right", lid_rp),
                    ("knob", knob), ("fit_test", fit)):
        m.export(os.path.join(stl_dir, f"{name}.stl"))

    if not args.stl_only:
        renders = os.path.join(here, "renders" + suffix)
        os.makedirs(renders, exist_ok=True)
        render(build_assembly(p, [body_l, body_r], [lid_l, lid_r], knob),
               os.path.join(renders, "assembled.png"), yaw=-24, pitch=40)
        render(build_assembly(p, [body_l, body_r], [lid_l, lid_r], knob, exploded=True),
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
