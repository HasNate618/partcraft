import cadquery as cq

L, W, H = 140.0, 90.0, 25.0
WALL, BASE, R_OUT = 2.5, 4.0, 8.0
R_IN = R_OUT - WALL
WELL_D = 8.0
DECK = BASE + WELL_D
D1, D2, RIDGE = 40.0, 55.0, 6.0

body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(R_OUT)
cavity = (
    cq.Workplane("XY").workplane(offset=DECK)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H - DECK + 1.0)
    .edges("|Z").fillet(R_IN)
)
shell = body.cut(cavity)
print("V_body", body.val().Volume())
print("V_cavity", cavity.val().Volume())
print("V_shell", shell.val().Volume())