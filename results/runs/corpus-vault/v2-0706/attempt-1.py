import cadquery as cq

# ------------------------------------------------------------------
# pet toy bin -- open tapered tub, rim lip, handle slots, vents, drains
# ------------------------------------------------------------------
H       = 110.0          # overall height
WB, DB  = 170.0, 130.0   # outer footprint at the base
WT, DT  = 190.0, 150.0   # outer footprint at the rim
RB, RT  = 25.0, 30.0     # corner radii (base / top)
WALL    = 3.5            # wall thickness
FLOOR   = 4.0            # floor thickness
LIP     = 4.5            # rim lip overhang per side
LIP_Z   = 100.0          # height where the rim flare starts
VENT_D  = 7.0
DRAIN_D = 6.0

SX = (WT - WB) / 2.0 / H          # wall slope in X
SY = (DT - DB) / 2.0 / H          # wall slope in Y
SR = (RT - RB) / H                # corner radius growth per mm height


def rrect(w, d, r, z):
    """rounded-rectangle wire centred on the Z axis at height z"""
    return (cq.Workplane("XY", origin=(0, 0, z))
            .rect(w, d).vertices().fillet(r).wire())


def outer_at(z):
    return (WB + 2 * SX * z, DB + 2 * SY * z, RB + SR * z)


def inner_at(z):
    w, d, r = outer_at(z)
    return (w - 2 * WALL, d - 2 * WALL, r - WALL)


def wp(solid):
    return cq.Workplane("XY").newObject([solid])


# ---- outer shell (tapered, rounded corners) ----
ob, ot = outer_at(0.0), outer_at(H)
outer = cq.Solid.makeLoft([rrect(ob[0], ob[1], ob[2], 0.0),
                           rrect(ot[0], ot[1], ot[2], H)], ruled=True)
outer = wp(outer).edges("<Z").fillet(2.0).val()

# ---- cavity ----
ib, it = inner_at(FLOOR), inner_at(H)
cavity = cq.Solid.makeLoft([rrect(ib[0], ib[1], ib[2], FLOOR),
                            rrect(it[0], it[1], it[2], H)], ruled=True)
cavity = wp(cavity).edges("<Z").fillet(4.0).val()

body = outer.cut(cavity)

# ---- flared rim lip ----
lz0 = outer_at(LIP_Z)
lip = cq.Solid.makeLoft([rrect(lz0[0], lz0[1], lz0[2], LIP_Z),
                         rrect(WT + 2 * LIP, DT + 2 * LIP, RT + LIP, H)],
                        ruled=True)
body = body.fuse(lip.cut(cavity))

# ---- soften the rim ----
body = wp(body).edges(">Z").fillet(1.5).val()

# ---- handle slots in both short ends ----
body = body.cut(cq.Workplane("YZ", origin=(0, 0, 88))
                .slot2D(20, 40).extrude(120, both=True).val())

# ---- ventilation holes ----
cutters = []
for z in (22.0, 42.0):
    for x in (-48, -32, -16, 0, 16, 32, 48):
        cutters.append(cq.Workplane("XZ", origin=(x, 0, z))
                       .circle(VENT_D / 2).extrude(120, both=True).val())
    for y in (-36, -18, 0, 18, 36):
        cutters.append(cq.Workplane("YZ", origin=(0, y, z))
                       .circle(VENT_D / 2).extrude(120, both=True).val())
for c in cutters:
    body = body.cut(c)

# ---- floor drains ----
for x in (-30, 0, 30):
    for y in (-22, 22):
        body = body.cut(cq.Workplane("XY", origin=(x, y, -1))
                        .circle(DRAIN_D / 2).extrude(8).val())

result = body