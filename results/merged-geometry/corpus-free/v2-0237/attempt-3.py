import cadquery as cq

# ---------------- dimensions (mm) ----------------
H        = 118.0                 # pot body height
R_BOT    = 42.0                  # outer radius at base
R_TOP    = 68.0                  # outer radius at rim
T_WALL   = 3.0
T_FLOOR  = 4.5
SLOPE    = (R_TOP - R_BOT) / H

TAB_W    = 70.0                  # keyhole tab width
TAB_T    = 8.0                   # tab thickness into the room
TAB_BOT  = 115.0                 # tab starts just below rim (fuses with body)
TAB_TOP  = 172.0
POCKET_D = 4.0                   # screw-head pocket depth in back face

DRAIN_R  = 2.5

# ---------------- pot body ----------------
outer = (
    cq.Workplane("XY")
    .circle(R_BOT)
    .workplane(offset=H)
    .circle(R_TOP)
    .loft(ruled=True)
)

z_cut  = H + 12.0
ri_bot = R_BOT + SLOPE * T_FLOOR - T_WALL
ri_top = R_BOT + SLOPE * z_cut - T_WALL

inner = (
    cq.Workplane("XY", origin=(0, 0, T_FLOOR))
    .circle(ri_bot)
    .workplane(offset=z_cut - T_FLOOR)
    .circle(ri_top)
    .loft(ruled=True)
)

halfspace = (
    cq.Workplane("XY")
    .box(600, 600, 600, centered=(True, True, False))
    .translate((300, 0, -50))
)

body = outer.cut(inner).intersect(halfspace)

# ---------------- wall tab with keyhole ----------------
R_CORNER = 10.0
c45 = R_CORNER * 0.70710678
tab_prof = (
    cq.Workplane("YZ")
    .moveTo(-TAB_W / 2, TAB_BOT)
    .lineTo(TAB_W / 2, TAB_BOT)
    .lineTo(TAB_W / 2, TAB_TOP - R_CORNER)
    .threePointArc(
        (TAB_W / 2 - R_CORNER + c45, TAB_TOP - R_CORNER + c45),
        (TAB_W / 2 - R_CORNER, TAB_TOP),
    )
    .lineTo(-TAB_W / 2 + R_CORNER, TAB_TOP)
    .threePointArc(
        (-TAB_W / 2 + R_CORNER - c45, TAB_TOP - R_CORNER + c45),
        (-TAB_W / 2, TAB_TOP - R_CORNER),
    )
    .close()
)
tab = tab_prof.extrude(TAB_T)
body = body.union(tab)

# ---------------- keyhole mount (screw: head dia 12 x 3, shank dia 5) --------
KEY_Z = 155.0                     # centre of the entry hole
REST_Z = 147.0                    # where the shank sits when hanging

# entry hole through the tab
entry = (
    cq.Workplane("YZ").workplane(offset=-1)
    .center(0, KEY_Z).circle(6.5)
    .extrude(10)
)
# narrow slot the shank slides down into
slot = cq.Workplane("XY").box(10, 6.5, 8).translate((4, 0, 151))
# screw-head pocket, open on the wall side only
pocket = (
    cq.Workplane("YZ").workplane(offset=-1)
    .center(0, KEY_Z).circle(7.5)
    .extrude(POCKET_D + 1)
)
pocket_slot = cq.Workplane("XY").box(5, 15, 15).translate((1.5, 0, 147.5))

body = body.cut(entry).cut(slot).cut(pocket).cut(pocket_slot)

# ---------------- drainage holes ----------------
for hx, hy in [(18, 0), (13, 16), (13, -16)]:
    body = body.cut(
        cq.Workplane("XY", origin=(0, 0, -1)).center(hx, hy).circle(DRAIN_R).extrude(10)
    )

result = body