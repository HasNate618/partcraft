import cadquery as cq

L, W, H = 350.0, 90.0, 80.0
R_OUT, WALL, FLOOR = 8.0, 3.0, 4.0
LIP_W = 10.0                 # rim lip width measured from the outer face
LIP_CH = LIP_W - WALL        # 7.0 mm horizontal undercut -> 45 deg chamfer
LIP_Z0 = 70.0                # bottom of the full-width rim band
CH_Z0 = LIP_Z0 - LIP_CH      # 63.0
R_IN = R_OUT - WALL          # 5.0
R_LIP = 2.0
DRAIN_D = 6.0


def rbox(w, h, r, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0)
            .rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r))


def sect(w, h, r, z):
    s = rbox(w, h, r, z - 0.25, z)
    return s.faces(">Z").wires().val()


# outer shell of the box
outer = rbox(L, W, R_OUT, 0.0, H)

# inner cavity: straight walls, then a 45 deg inward step up to the rim lip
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