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

inner_span = L - 2 * WALL
block = D1 + RIDGE + D2
x0 = WALL + (inner_span - block) / 2.0
c1 = (x0 + D1 / 2.0, W / 2.0)
c2 = (x0 + D1 + RIDGE + D2 / 2.0, W / 2.0)

w_small = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(c1[0], c1[1]).circle(D1 / 2.0).extrude(DECK - BASE + 1.0)
)
w_large = (
    cq.Workplane("XY").workplane(offset=BASE)
    .center(c2[0], c2[1]).circle(D2 / 2.0).extrude(DECK - BASE + 1.0)
)

v_report = shell.val().Volume() / 1000.0   # encode in the bbox X of the diagnostic solid
v2 = w_small.val().Volume() / 1000.0
v3 = w_large.val().Volume() / 1000.0

result = cq.Workplane("XY").box(v_report, 1.0, 1.0)