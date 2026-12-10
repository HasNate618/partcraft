import cadquery as cq

# ---------------- dimensions (mm) ----------------
HUB_R      = 9.0        # stem hub radius  (18 dia)
HUB_H      = 9.0
CONE_H     = 9.0        # 45 deg flare under the grip (prints support free)
GRIP_R     = 18.0       # 36 dia grip
GRIP_TOP_Z = 30.0
DOME_R     = 4.0        # rounded top rim
TOP_Z      = 34.0

N_FLUTES   = 8          # knurl flutes
FLUTE_R    = 4.0
FLUTE_D    = 18.5       # flute axis offset -> ~3.5 mm deep scallops

BORE_R     = 4.1        # 8.2 mm bore for the valve stem
BORE_DEPTH = 24.0
PIN_R      = 1.8        # 3.6 mm cross pin hole
PIN_Z      = 5.0

# ---------------- revolved body ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(HUB_R, 0)
    .lineTo(HUB_R, HUB_H)
    .lineTo(GRIP_R, HUB_H + CONE_H)
    .lineTo(GRIP_R, GRIP_TOP_Z)
    .threePointArc(
        (GRIP_R - DOME_R + DOME_R * 0.70711, GRIP_TOP_Z + DOME_R * 0.70711),
        (GRIP_R - DOME_R, TOP_Z),
    )
    .lineTo(0, TOP_Z)
    .close()
)
body = profile.revolve(360, (0, 0, 0), (0, 0, 1))

# soften the hub / flare junction (stress riser under torque)
body = body.edges(cq.selectors.BoxSelector((-9.5, -9.5, 8.9), (9.5, 9.5, 9.1))).fillet(2.0)

# ---------------- knurl flutes ----------------
for i in range(N_FLUTES):
    a = i * 360.0 / N_FLUTES
    tool = cq.Solid.makeCylinder(
        FLUTE_R, 30.0, cq.Vector(FLUTE_D, 0, 17.5), cq.Vector(0, 0, 1)
    )
    tool = tool.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a)
    body = body.cut(cq.Workplane(obj=tool))

# ---------------- valve stem bore ----------------
body = body.cut(
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(BORE_R)
    .extrude(BORE_DEPTH + 1.0)
)

# ---------------- cross pin hole ----------------
body = body.cut(
    cq.Workplane("YZ").center(0, PIN_Z).circle(PIN_R).extrude(24.0, both=True)
)

# ---------------- raised direction pointer ----------------
pointer = (
    cq.Workplane("XY")
    .workplane(offset=32.5)
    .moveTo(2.0, -2.5)
    .lineTo(2.0, 2.5)
    .lineTo(13.0, 0.0)
    .close()
    .extrude(3.0)
)
body = body.union(pointer)

result = body