import cadquery as cq
from math import tan, radians, sqrt, cos, sin

# ---- nominal envelope (outer, measured at the TOP rim) ----
L = 260.0          # length  (X)
W = 200.0          # width   (Y)
H = 15.0           # height  (Z)
T = 1.5            # wall + floor thickness
R = 8.0            # corner radius
DRAFT = radians(2.0)

INSET = H * tan(DRAFT)          # horizontal draft inset per side (bottom vs top)
S = 1.0 / sqrt(2.0)


def rrect(length, width, radius, z):
    """Rounded rectangle wire, centred on the Z axis, at height z."""
    a = length / 2.0 - radius
    b = width / 2.0 - radius
    hx, hy = length / 2.0, width / 2.0
    wp = (cq.Workplane("XY", origin=(0, 0, z))
          .moveTo(-a, -hy)
          .lineTo(a, -hy)
          .threePointArc((a + radius * S, -b - radius * S), (hx, -b))
          .lineTo(hx, b)
          .threePointArc((a + radius * S, b + radius * S), (a, hy))
          .lineTo(-a, hy)
          .threePointArc((-a - radius * S, b + radius * S), (-hx, b))
          .lineTo(-hx, -b)
          .threePointArc((-a - radius * S, -b - radius * S), (-a, -hy))
          .close())
    return wp.wires().val()


# ---- outer body: ruled loft, bottom smaller so walls carry 2 deg draft ----
outer = cq.Solid.makeLoft([rrect(L - 2 * INSET, W - 2 * INSET, R, 0.0),
                           rrect(L, W, R, H)], ruled=True)

# ---- front finger lip: projects 10 mm from the front face at the rim ----
lip = (cq.Workplane("XY").box(15.0, 199.0, 2.0)
       .translate((-132.5, 0.0, H - 1.0))
       .edges("|Z").fillet(6.0))

# ---- inner cavity: walls parallel to the outer walls, 1.5 mm floor ----
ztop = H + 6.0
cb_L = L - 2 * INSET + 2 * T * tan(DRAFT) - 2 * T
cb_W = W - 2 * INSET + 2 * T * tan(DRAFT) - 2 * T
ct_L = L - 2 * T + 2 * (ztop - H) * tan(DRAFT)
ct_W = W - 2 * T + 2 * (ztop - H) * tan(DRAFT)
cav = cq.Solid.makeLoft([rrect(cb_L, cb_W, R - T, T),
                         rrect(ct_L, ct_W, R - T, ztop)], ruled=True)

# ---- fuse lip, then open the top ----
tray = (cq.Workplane("XY").add(outer)
        .union(lip)
        .cut(cq.Workplane("XY").add(cav)))

# ---- tilt so the 270 mm overall length clears the 250 x 210 bed ----
ANG = 26.0
result = tray.rotate((0, 0, 0), (0, 1, 0), ANG)