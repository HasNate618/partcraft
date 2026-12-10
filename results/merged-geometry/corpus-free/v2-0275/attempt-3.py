import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 350.0, 90.0, 80.0     # overall length, width, height
WALL, FLOOR = 3.0, 4.0          # wall thickness, floor thickness
R_OUT = 8.0                     # vertical corner radius (outer)
LIP_W, LIP_T = 10.0, 4.0        # rim lip width / thickness
DRAIN_D = 6.0                   # drain hole diameter
R_IN = R_OUT - WALL             # 5.0 mm cavity corner radius


def rounded_prism(l, w, r, z, h):
    """Rounded-rectangle prism, vertical corner radius r, base at height z."""
    return (cq.Workplane("XY").workplane(offset=z)
            .rect(l, w).extrude(h).edges("|Z").fillet(r))


def rounded_wire(l, w, r, z):
    """Outer wire of a rounded rectangle lying at height z."""
    return rounded_prism(l, w, r, z, 1.0).faces("<Z").val().outerWire()


# ---------------- open box: 3 mm walls, 4 mm floor ----------------
outer = rounded_prism(L, W, R_OUT, 0.0, H)
cavity = rounded_prism(L - 2 * WALL, W - 2 * WALL, R_IN, FLOOR, H)
shell = outer.val().cut(cavity.val()).clean()

# ---------------- rim lip: 10 mm wide (measured from the outside face),
#                 4 mm thick, 45 deg tapered underside (support free) ----------------
lip_in_L = L - 2 * LIP_W        # 330 mm
lip_in_W = W - 2 * LIP_W        #  70 mm
flat_bot = H - LIP_T            # 76 mm
taper_h = LIP_W - WALL          #  7 mm rise over 7 mm inward = 45 deg
taper_bot = flat_bot - taper_h  # 69 mm

lip_solid = rounded_prism(L - 2 * WALL, W - 2 * WALL, R_IN, taper_bot, H - taper_bot)

w1 = rounded_wire(L - 2 * WALL, W - 2 * WALL, R_IN, taper_bot)
w2 = rounded_wire(lip_in_L, lip_in_W, R_IN, flat_bot)
taper = cq.Solid.makeLoft([w1, w2], False)
lip_hole = taper.fuse(rounded_prism(lip_in_L, lip_in_W, R_IN, flat_bot, LIP_T + 1.0).val()).clean()

lip_ring = lip_solid.val().cut(lip_hole).clean()
result = cq.Workplane("XY").add(shell).add(lip_ring).combine()

# ---------------- four 6 mm drain holes through the floor ----------------
for x in (-100.0, 100.0):
    for y in (-22.0, 22.0):
        hole = (cq.Workplane("XY").workplane(offset=-1.0)
                .center(x, y).circle(DRAIN_D / 2.0).extrude(FLOOR + 2.0))
        result = result.cut(hole)

result = result.clean().solids().val()