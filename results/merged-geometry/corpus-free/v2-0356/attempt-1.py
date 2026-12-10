import cadquery as cq

# ---- parameters -------------------------------------------------------------
L, W, H = 180.0, 100.0, 10.0      # outer length, width, rim height
WALL, FLOOR_T = 2.0, 2.0          # wall and floor thickness
R_OUT = 5.0                       # outer corner radius
DIV_T = 2.0                       # divider thickness
DIV_POS = (-30.0, 30.0)           # 60 mm and 120 mm from the left end (left end at x=-90)

# ---- outer shell ------------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT)
)

# ---- inner cavity (2 mm walls, 2 mm floor, open top) ------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_T)
    .box(L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT - WALL)
)

result = outer.cut(cavity)

# ---- two 2 mm dividers, full rim height, flush with the top -----------------
for x in DIV_POS:
    div = (
        cq.Workplane("XY")
        .box(DIV_T, W - 2 * WALL + 0.6, H - FLOOR_T, centered=(True, True, False))
        .translate((x, 0.0, FLOOR_T))
    )
    result = result.union(div)

result = result.clean()