import cadquery as cq
import math

L, W, H = 260.0, 200.0, 15.0
T = 1.5          # wall & floor thickness
R = 8.0          # corner radius
DRAFT = 2.0      # degrees
d = H * math.tan(math.radians(DRAFT))   # horizontal draft gain over full height (~0.524)

# outer profile half-sizes: top is the nominal 260 x 200, draft makes bottom smaller
hx_t, hy_t = L / 2.0, W / 2.0
hx_b, hy_b = hx_t - d, hy_t - d
r_t, r_b = R, R - d


def rrect_wire(hx, hy, rad, z):
    """Closed rounded-rectangle wire at height z."""
    cx, cy = hx - rad, hy - rad
    s2 = rad * math.sqrt(0.5)
    wp = (cq.Workplane("XY").workplane(offset=z)
          .moveTo(cx, hy)
          .lineTo(-cx, hy)
          .threePointArc((-cx - s2, cy + s2), (-hx, cy))
          .lineTo(-hx, -cy)
          .threePointArc((-cx - s2, -cy - s2), (-cx, -hy))
          .lineTo(cx, -hy)
          .threePointArc((cx + s2, -cy - s2), (hx, -cy))
          .lineTo(hx, cy)
          .threePointArc((cx + s2, cy + s2), (cx, hy)))
    return cq.Wire.assembleEdges(wp.edges().vals())


def outer_at(z):
    f = z / H
    return (hx_b + (hx_t - hx_b) * f,
            hy_b + (hy_t - hy_b) * f,
            r_b + (r_t - r_b) * f)


def inner_at(z):
    """Cavity profile = outer profile offset inward by wall thickness."""
    hx, hy, rr = outer_at(z)
    return (hx - T, hy - T, rr - T)


# ---- outer shell (drafted, from base) ----
outer = cq.Solid.makeLoft([rrect_wire(hx_b, hy_b, r_b, 0.0),
                           rrect_wire(hx_t, hy_t, r_t, H)], ruled=True)

# ---- cavity cutter (open top, flat floor at z = T) ----
zi0, zi1 = T, H + 2.0
a = inner_at(zi0)
b = inner_at(zi1)
cutter = cq.Solid.makeLoft([rrect_wire(a[0], a[1], a[2], zi0),
                            rrect_wire(b[0], b[1], b[2], zi1)], ruled=True)

tray = outer.cut(cutter)

# ---- 10 mm front finger lip (top of front wall, flush with rim) ----
lip_x = 123.0        # half length in X
lip_y0 = -110.0      # outer tip (10 mm proud of the y = -100 front face)
lip_y1 = -98.8       # buried inside front wall material
lip_hy = (lip_y1 - lip_y0) / 2.0
lip_cy = (lip_y1 + lip_y0) / 2.0
w_lo = rrect_wire(lip_x, lip_hy, lip_hy, 13.0).translate(cq.Vector(0, lip_cy, 0))
w_hi = rrect_wire(lip_x, lip_hy, lip_hy, 15.0).translate(cq.Vector(0, lip_cy, 0))
lip = cq.Solid.makeLoft([w_lo, w_hi], ruled=True)

tray = cq.Workplane("XY").add(outer)
tray = tray.cut(cq.Workplane("XY").add(cutter), clean=False)
tray = tray.union(cq.Workplane("XY").add(lip), clean=False)
tray = tray.clean()


def find_solids(sh):
    if isinstance(sh, cq.Solid):
        return [sh]
    out = []
    for ch in (getattr(sh, "children", None) or []):
        out.extend(find_solids(ch))
    return out


sols = find_solids(tray.val())
result = sols[0] if sols else tray.val()