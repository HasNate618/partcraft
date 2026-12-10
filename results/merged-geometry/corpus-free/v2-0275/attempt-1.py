import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 350.0, 90.0, 80.0     # outer length, width, height
WALL, FLOOR = 3.0, 4.0          # wall thickness, floor thickness
R_OUT = 8.0                     # vertical corner radius (outer)
LIP_W, LIP_T = 10.0, 4.0        # rim lip width / thickness
DRAIN_D = 6.0                   # drain hole diameter

# ---------------- main wall body ----------------
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
body = body.edges("|Z").fillet(R_OUT)

# ---------------- rim lip: 45 deg flare up to a flat 10 mm wide lip ----------------
def rounded_wire(l, w, r, z):
    return (cq.Workplane("XY").workplane(offset=z)
            .rect(l, w).vertices().fillet(r).wires().val())

flare_bottom = H - LIP_T - LIP_W
w1 = rounded_wire(L, W, R_OUT, flare_bottom)
w2 = rounded_wire(L + 2 * LIP_W, W + 2 * LIP_W, R_OUT + LIP_W, H - LIP_T)
flare = cq.Solid.makeLoft([w1, w2], False)

rim = (cq.Workplane("XY").workplane(offset=H - LIP_T)
       .rect(L + 2 * LIP_W, W + 2 * LIP_W).vertices().fillet(R_OUT + LIP_W)
       .extrude(LIP_T))

outer = (cq.Workplane("XY")
         .add(body.val()).add(flare).add(rim.val())
         .combine())

# ---------------- hollow it out (3 mm walls, 4 mm floor) ----------------
cavity = (cq.Workplane("XY").workplane(offset=FLOOR)
          .rect(L - 2 * WALL, W - 2 * WALL).vertices().fillet(R_OUT - WALL)
          .extrude(H))
result = outer.cut(cavity)

# ---------------- four 6 mm drain holes in the floor ----------------
for x in (-100.0, 100.0):
    for y in (-22.0, 22.0):
        hole = (cq.Workplane("XY").workplane(offset=-1.0)
                .center(x, y).circle(DRAIN_D / 2.0).extrude(FLOOR + 2.0))
        result = result.cut(hole)

result = result.clean().solids().val()