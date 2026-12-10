import cadquery as cq

# ---- overall envelope -------------------------------------------------
L, W, H = 120.0, 85.0, 20.0     # outer footprint / height (mm)
R = 14.0                         # outer corner radius
WALL = 5.0                       # side wall thickness
FLOOR = 4.0                      # floor thickness

# ---- body: rounded-rectangle tray ------------------------------------
body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(R)
body = body.faces("<Z").edges().chamfer(0.8)   # small base chamfer for bed adhesion

# ---- hollow the dish ---------------------------------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .rect(L - 2 * WALL, W - 2 * WALL)
    .extrude(H)                                # runs past the top so it cuts clean
    .edges("|Z")
    .fillet(R - WALL)
)
body = body.cut(cavity)

# ---- drain slots through the floor (between the soap ribs) ------------
for x in (-21.0, 0.0, 21.0):
    slot = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 2.0)
        .center(x, 0)
        .rect(6.0, 40.0)
        .extrude(FLOOR + 1.0)
        .edges("|Z")
        .fillet(2.9)
    )
    body = body.cut(slot)

# ---- raised ribs that keep the soap out of the water ------------------
for x in (-31.5, -10.5, 10.5, 31.5):
    rib = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR)
        .center(x, 0)
        .rect(3.2, 58.0)
        .extrude(3.2)
        .edges("|Z")
        .fillet(1.5)
        .edges(">Z")
        .fillet(0.8)
    )
    body = body.union(rib)

# ---- soften the rim (both outer and inner top edges) ------------------
result = body.edges(">Z").fillet(1.5)