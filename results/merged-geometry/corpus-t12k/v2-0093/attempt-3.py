import cadquery as cq

# ---------------- parameters (mm) ----------------
BODY_D   = 160.0     # footprint diameter (sits on the shelf)
BODY_H   = 36.0      # overall height
DISH_R   = 120.0     # spherical radius of the cradle dish (matches helmet shell)
DISH_LOW = 10.0      # height of the dish's lowest point above the shelf
Z0       = DISH_LOW + DISH_R   # sphere centre height
TOP_R    = 3.0       # rounded rim
BOT_CH   = 1.5       # bottom chamfer (elephant-foot relief)
DRAIN_R  = 45.0      # drain holes pitch radius
DRAIN_D  = 6.0       # drain hole diameter

# ---- main body: heavy, stable cylindrical foot ----
body = (
    cq.Workplane("XY")
    .circle(BODY_D / 2.0)
    .extrude(BODY_H)
    .faces(">Z").edges().fillet(TOP_R)
    .faces("<Z").edges().chamfer(BOT_CH)
)

# ---- spherical cradle dish cut from the top ----
dish_tool = cq.Workplane("XY").sphere(DISH_R).translate((0, 0, Z0))
body = body.cut(dish_tool)

# ---- drain / vent holes through the dish floor ----
holes = (
    cq.Workplane("XY")
    .pushPoints([(DRAIN_R, 0), (-DRAIN_R, 0), (0, DRAIN_R), (0, -DRAIN_R)])
    .circle(DRAIN_D / 2.0)
    .extrude(BODY_H + 10)
    .translate((0, 0, -5))
)
body = body.cut(holes)

result = body