import cadquery as cq

# ---- Parameters (mm) ----
OD      = 130.0   # outer diameter of saucer
H       = 20.0    # rim height
WALL    = 2.0     # wall thickness
FLOOR   = 2.0     # floor thickness

PLAT_D  = 60.0    # raised inner platform diameter
PLAT_H  = 15.0    # how far the platform is raised off the saucer floor
SLOT_W  = 4.0     # drain slot width
SLOT_R0 = 8.0     # slot inner start radius
SLOT_R1 = PLAT_D/2 + 2.0   # slot outer end (clears the platform edge)

# ---- Outer shell with open top ----
body = cq.Workplane("XY").circle(OD/2).extrude(H)

# hollow it out: 2 mm wall, 2 mm floor
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(OD/2 - WALL)
    .extrude(H + 1.0)
)
body = body.cut(cavity)

# ---- Raised inner platform (pot rests on this) ----
platform = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(PLAT_D/2)
    .extrude(PLAT_H)
)
body = body.union(platform)

# ---- Three 4 mm drain slots, radial, 120 deg apart, full platform depth ----
for i in range(3):
    slot = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR)
        .center((SLOT_R0 + SLOT_R1)/2.0, 0)
        .rect(SLOT_R1 - SLOT_R0, SLOT_W)
        .extrude(PLAT_H + 1.5)
    )
    slot = slot.rotate((0, 0, 0), (0, 0, 1), i*120)
    body = body.cut(slot)

result = body