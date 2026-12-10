import cadquery as cq

# ---- parameters (mm) ----
L, W, H     = 160.0, 100.0, 24.0   # outer footprint / height
CORNER      = 38.0                 # outer corner radius (pill shape)
WALL, FLOOR = 6.0, 6.0
RIM_R       = 2.0
FLOOR_R     = 4.0
BASE_R      = 2.0

DIV_W, DIV_TOP, DIV_X = 6.0, 16.0, 20.0
RECESS_D, RECESS_DEPTH, RECESS_CH = 46.0, 3.0, 1.5

# ---- outer body ----
body = (
    cq.Workplane("XY")
      .rect(L, W)
      .extrude(H)
      .edges("|Z").fillet(CORNER)
)
body = body.edges("<Z").fillet(BASE_R)

# ---- hollow it out ----
cavity = (
    cq.Workplane("XY")
      .workplane(offset=FLOOR)
      .rect(L - 2 * WALL, W - 2 * WALL)
      .extrude(H)
      .edges("|Z").fillet(CORNER - WALL)
)
body = body.cut(cavity)

# soften floor-to-wall junction
body = body.edges(
    cq.selectors.BoxSelector((-L / 2, -W / 2, FLOOR - 0.5),
                             ( L / 2,  W / 2, FLOOR + 0.5))
).fillet(FLOOR_R)

# round the rim
body = body.edges(">Z").fillet(RIM_R)

# ---- divider wall between the two bays ----
divider = (
    cq.Workplane("XY")
      .workplane(offset=FLOOR)
      .center(DIV_X, 0)
      .rect(DIV_W, W - 2 * WALL + 8)      # ends buried into the side walls
      .extrude(DIV_TOP - FLOOR)
      .edges(">Z").fillet(2.0)
)
body = body.union(divider)

# ---- shallow locating recess for the watch ----
recess = (
    cq.Workplane("XY")
      .workplane(offset=FLOOR - RECESS_DEPTH)
      .center(48.5, 0)
      .circle(RECESS_D / 2)
      .extrude(RECESS_DEPTH)
      .faces(">Z").edges().chamfer(RECESS_CH)
)
body = body.cut(recess)

result = body