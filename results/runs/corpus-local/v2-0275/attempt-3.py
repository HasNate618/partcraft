import cadquery as cq

# Herb planter box, drawn to the requested size.
L, W, H = 350.0, 90.0, 80.0          # overall length x width x height
R_OUT, WALL, FLOOR = 8.0, 3.0, 4.0   # corner radius, wall, floor
LIP_W = 10.0                         # rim lip width, measured on the top face
LIP_CH = LIP_W - WALL                # 7.0 mm inward step -> 45 deg (self-supporting)
LIP_Z0 = 70.0                        # underside of the full-depth rim band
CH_Z0 = LIP_Z0 - LIP_CH              # 63.0 chamfer starts here
R_IN = R_OUT - WALL                  # 5.0 inner corner radius
R_LIP = 2.0
DRAIN_D = 6.0


def rbox(w, h, r, z0, z1):
    """Rounded-rectangle prism with vertical corner radius r."""
    return (cq.Workplane("XY").workplane(offset=z0)
            .rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r))


def sect(w, h, r, z):
    """Rounded-rectangle wire at height z (used as a loft section)."""
    s = rbox(w, h, r, z - 0.25, z)
    return s.faces(">Z").wires().val()


outer = rbox(L, W, R_OUT, 0.0, H)

# cavity: straight 3 mm walls up to z=63, 45 deg inward transition, then the
# 10 mm rim band (top face 10 mm wide all round) up to the open top
cav = cq.Solid.makeLoft([
    sect(L - 2 * WALL, W - 2 * WALL, R_IN, FLOOR),
    sect(L - 2 * WALL, W - 2 * WALL, R_IN, CH_Z0),
    sect(L - 2 * LIP_W, W - 2 * LIP_W, R_LIP, LIP_Z0),
    sect(L - 2 * LIP_W, W - 2 * LIP_W, R_LIP, H),
], ruled=True)

planter = outer.cut(cq.Workplane("XY").newObject([cav]))

# four 6 mm drain holes through the 4 mm floor
for x, y in [(-120, -20), (-120, 20), (120, -20), (120, 20)]:
    planter = planter.cut(
        cq.Workplane("XY").workplane(offset=-1.0)
        .center(x, y).circle(DRAIN_D / 2.0).extrude(FLOOR + 2.0)
    )

result = planter