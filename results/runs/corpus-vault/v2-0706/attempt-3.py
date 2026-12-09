import cadquery as cq

# ------------------------------------------------------------------
# pet toy bin -- open tapered tub, rim lip, handle slots, vents, drains
# ------------------------------------------------------------------
H       = 110.0          # overall height
WB, DB  = 170.0, 130.0   # outer footprint at the base
WT, DT  = 190.0, 150.0   # outer footprint just below the rim
R       = 28.0           # corner radius (walls / rim)
WALL    = 3.5            # wall thickness
FLOOR   = 4.0            # floor thickness
LIP     = 4.5            # rim lip overhang per side
LIP_H   = 5.0            # rim lip height
VENT_D  = 7.0
DRAIN_D = 6.0

SX = (WT - WB) / 2.0 / H          # wall slope in X
SY = (DT - DB) / 2.0 / H          # wall slope in Y


class AtZ(cq.selectors.Selector):
    """selects the edges whose centre sits at height z"""

    def __init__(self, z, tol=0.6):
        self.z = z
        self.tol = tol

    def filter(self, objectList):
        return [o for o in objectList if abs(o.Center().z - self.z) <= self.tol]


def rect_wire(w, d, z):
    return cq.Workplane("XY", origin=(0, 0, z)).rect(w, d).wire().val()


def outer_at(z):
    return WB + 2 * SX * z, DB + 2 * SY * z


def inner_at(z):
    w, d = outer_at(z)
    return w - 2 * WALL, d - 2 * WALL


def wp(solid):
    return cq.Workplane("XY").newObject([solid])


# ---- outer shell: tapered box with rounded corners ----
ob, ot = outer_at(0.0), outer_at(H)
outer = cq.Solid.makeLoft([rect_wire(ob[0], ob[1], 0.0),
                           rect_wire(ot[0], ot[1], H)], ruled=True)
outer = wp(outer).edges(AtZ(H / 2.0)).fillet(R).val()      # round the corners
outer = wp(outer).edges(AtZ(0.0)).fillet(2.5).val()        # base edge relief

# ---- cavity ----
ib, it = inner_at(FLOOR), inner_at(H)
cavity = cq.Solid.makeLoft([rect_wire(ib[0], ib[1], FLOOR),
                            rect_wire(it[0], it[1], H)], ruled=True)
cavity = wp(cavity).edges(AtZ((FLOOR + H) / 2.0)).fillet(R - WALL).val()
cavity = wp(cavity).edges(AtZ(FLOOR)).fillet(4.0).val()    # easy-clean base radius

body = outer.cut(cavity)

# ---- rim lip ----
lb = outer_at(H - LIP_H)
lip = cq.Solid.makeLoft([rect_wire(lb[0], lb[1], H - LIP_H),
                         rect_wire(WT + 2 * LIP, DT + 2 * LIP, H)], ruled=True)
lip = wp(lip).edges(AtZ(H - LIP_H / 2.0)).fillet(R).val()
body = body.fuse(lip.cut(cavity))

# ---- soften the rim ----
body = wp(body).edges(">Z").fillet(1.5).val()

# ---- handle slots in both short ends ----
body = body.cut(cq.Workplane("YZ", origin=(0, 0, 88))
                .slot2D(20, 40).extrude(120, both=True).val())

# ---- ventilation holes ----
for z in (22.0, 42.0):
    for x in (-48, -32, -16, 0, 16, 32, 48):
        body = body.cut(cq.Workplane("XZ", origin=(x, 0, z))
                        .circle(VENT_D / 2).extrude(120, both=True).val())
    for y in (-34, -17, 0, 17, 34):
        body = body.cut(cq.Workplane("YZ", origin=(0, y, z))
                        .circle(VENT_D / 2).extrude(120, both=True).val())

# ---- floor drains ----
for x in (-30, 0, 30):
    for y in (-22, 22):
        body = body.cut(cq.Workplane("XY", origin=(x, y, -1))
                        .circle(DRAIN_D / 2).extrude(8).val())

result = body