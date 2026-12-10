import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 350.0, 90.0, 80.0     # outer length, width, height
WALL, FLOOR = 3.0, 4.0          # wall thickness, floor thickness
R_OUT = 8.0                     # vertical corner radius (outer)
LIP_W, LIP_T = 10.0, 4.0        # rim lip width / thickness
DRAIN_D = 6.0                   # drain hole diameter


def rounded_prism(l, w, r, z, h):
    """Rounded-rectangle prism, vertical corner radius r, base at z."""
    return (cq.Workplane("XY").workplane(offset=z)
            .rect(l, w).extrude(h).edges("|Z").fillet(r))


def rounded_wire(l, w, r, z):
    """Outer wire of a rounded rectangle at height z."""
    return rounded_prism(l, w, r, z, 1.0).faces("<Z").val().outerWire()


# ---------------- main wall body ----------------
body = rounded_prism(L, W, R_OUT, 0.0, H)

# ---------------- rim lip: 45 deg flare up to a flat 10 mm wide lip ----------------
flare_bottom = H - LIP_T - LIP_W
w1 = rounded_wire(L, W, R_OUT, flare_bottom)
w2 = rounded_wire(L + 2 * LIP_W, W + 2 * LIP_W, R_OUT + LIP_W, H - LIP_T)
flare = cq.Solid.makeLoft([w1, w2], False)

rim = rounded_prism(L + 2 * LIP_W, W + 2 * LIP_W, R_OUT + LIP_W, H - LIP_T, LIP_T)

outer = body.val().fuse(flare).fuse(rim.val()).clean()

# ---------------- hollow it out (3 mm walls, 4 mm floor) ----------------
cavity = rounded_prism(L - 2 * WALL, W - 2 * WALL, R_OUT - WALL, FLOOR, H)

result = cq.Workplane("XY").add(outer).cut(cavity).clean()

# ---------------- four 6 mm drain holes in the floor ----------------
for x in (-100.0, 100.0):
    for y in (-22.0, 22.0):
        hole = (cq.Workplane("XY").workplane(offset=-1.0)
                .center(x, y).circle(DRAIN_D / 2.0).extrude(FLOOR + 2.0))
        result = result.cut(hole)

result = result.clean().solids().val()