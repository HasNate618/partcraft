import cadquery as cq

# ---------------- dimensions (mm) ----------------
BASE_D      = 86.0     # plinth diameter
BASE_H      = 8.0
R_BASE      = BASE_D / 2.0

R_CONE_BOT  = 31.0     # cup body, bottom radius
R_CONE_TOP  = 25.0     # cup body, top radius
TOP_Z       = 62.0     # overall height

BORE_R      = 17.5     # 35 mm socket -> fits typical 28-32 mm brush bases
BORE_FLOOR_Z = 14.0    # flat part of socket floor
CONE_TIP_Z  = 9.0      # socket floor drains down to here

DRAIN_R     = 2.5      # 5 mm drain hole through the bottom

# ---------------- plinth ----------------
base = (
    cq.Workplane("XY")
    .circle(R_BASE)
    .extrude(BASE_H)
    .faces(">Z").edges().fillet(2.0)      # soft top rim of the plinth
)

# ---------------- tapered cup body ----------------
cup = (
    cq.Workplane("XY")
    .workplane(offset=BASE_H)
    .circle(R_CONE_BOT)
    .workplane(offset=TOP_Z - BASE_H)
    .circle(R_CONE_TOP)
    .loft()
)

body = base.union(cup)

# ---------------- socket bore ----------------
body = body.cut(
    cq.Workplane("XY").workplane(offset=TOP_Z)
    .circle(BORE_R)
    .extrude(-(TOP_Z - BORE_FLOOR_Z))
)

# ---------------- conical socket floor (water runs to the centre) ----------------
body = body.cut(
    cq.Workplane("XY").workplane(offset=BORE_FLOOR_Z)
    .circle(BORE_R)
    .workplane(offset=-(BORE_FLOOR_Z - CONE_TIP_Z))
    .circle(0.5)
    .loft()
)

# ---------------- drain hole through the base ----------------
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0)
    .circle(DRAIN_R)
    .extrude(CONE_TIP_Z + 3.0)
)

# ---------------- crossed drain channels on the underside ----------------
slot = (
    cq.Workplane("XY")
    .box(2 * R_BASE + 8.0, 4.0, 3.0, centered=(True, True, True))
    .translate((0, 0, 0.7))                 # channel from z=-0.8 to z=+2.2
)
body = body.cut(slot)
body = body.cut(slot.rotate((0, 0, 0), (0, 0, 1), 90))

# ---------------- rolled lip on the socket opening ----------------
body = body.faces(">Z").edges().fillet(1.5)

result = body