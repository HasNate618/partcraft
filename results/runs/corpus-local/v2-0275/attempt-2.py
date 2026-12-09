import cadquery as cq

L, W, H = 240.0, 90.0, 80.0   # diagnostic: same design, shortened to fit the 250 mm bed
R_OUT, WALL, FLOOR = 8.0, 3.0, 4.0
LIP_W = 10.0
LIP_CH = LIP_W - WALL
LIP_Z0 = 70.0
CH_Z0 = LIP_Z0 - LIP_CH
R_IN = R_OUT - WALL
R_LIP = 2.0
DRAIN_D = 6.0


def rbox(w, h, r, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0)
            .rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r))


def sect(w, h, r, z):
    s = rbox(w, h, r, z - 0.25, z)
    return s.faces(">Z").wires().val()


outer = rbox(L, W, R_OUT, 0.0, H)

cav = cq.Solid.makeLoft([
    sect(L - 2 * WALL, W - 2 * WALL, R_IN, FLOOR),
    sect(L - 2 * WALL, W - 2 * WALL, R_IN, CH_Z0),
    sect(L - 2 * LIP_W, W - 2 * LIP_W, R_LIP, LIP_Z0),
    sect(L - 2 * LIP_W, W - 2 * LIP_W, R_LIP, H),
], ruled=True)

planter = outer.cut(cq.Workplane("XY").newObject([cav]))

for x, y in [(-78, -20), (-78, 20), (78, -20), (78, 20)]:
    planter = planter.cut(
        cq.Workplane("XY").workplane(offset=-1.0)
        .center(x, y).circle(DRAIN_D / 2.0).extrude(FLOOR + 2.0)
    )

result = planter