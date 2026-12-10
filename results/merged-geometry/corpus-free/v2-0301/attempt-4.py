import cadquery as cq

# ---- overall envelope -------------------------------------------------
W, D, H = 200.0, 140.0, 55.0   # outer width, depth, height of the insert
t, base, r_out = 2.0, 2.0, 9.0 # wall, floor, outer corner radius
tw = 1.8                        # divider thickness
div_top = H - 8.0               # dividers sit 8 mm below the rim

# ---- open-top shell ---------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(r_out)
)
cavity = (
    cq.Workplane("XY")
    .box(W - 2 * t, D - 2 * t, H, centered=(True, True, False))
    .translate((0, 0, base))
    .edges("|Z")
    .fillet(r_out - t)
)
body = outer.cut(cavity).edges(">Z").fillet(0.7)

# ---- dividers ---------------------------------------------------------
z0 = base - 1.0                 # sink 1 mm into the floor for a solid fuse
dh = div_top - z0
iy = D / 2 - 0.5                # reach 1.5 mm into front/back walls, stay inside

# pen slot wall (full depth), centre x = -45
d1 = (
    cq.Workplane("XY")
    .box(tw, 2 * iy, dh, centered=(True, True, False))
    .translate((-45.0, 0, z0))
    .edges(">Z").fillet(0.6)
)
# main vertical divider (full depth), centre x = 26
d2 = (
    cq.Workplane("XY")
    .box(tw, 2 * iy, dh, centered=(True, True, False))
    .translate((26.0, 0, z0))
    .edges(">Z").fillet(0.6)
)
# short horizontal divider splitting the middle column at y = 0
x_lo = -45.0 - tw / 2 - 1.0
x_hi = 26.0 + tw / 2 + 1.0
d3 = (
    cq.Workplane("XY")
    .box(x_hi - x_lo, tw, dh, centered=(True, True, False))
    .translate(((x_lo + x_hi) / 2, 0, z0))
    .edges(">Z").fillet(0.6)
)

result = body.union(d1).union(d2).union(d3)

# ---- finger notches in the long walls, for lifting the tray out -------
nr = 14.0                      # notch radius (14 mm deep hand hold)
for sx in (-70.0, 70.0):
    for sy in (-1.0, 1.0):
        y_lo = sy * (D / 2 + 0.5) - 3.0
        cutter = cq.Solid.makeCylinder(
            nr, 6.0, cq.Vector(sx, y_lo, H), cq.Vector(0, 1, 0)
        )
        result = result.cut(cq.Workplane("XY").newObject([cutter]))
