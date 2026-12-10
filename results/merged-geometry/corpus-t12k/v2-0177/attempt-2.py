import cadquery as cq
from cadquery import Vector

# ---------------- parameters (mm) ----------------
L        = 160.0    # clamp length along the oven handle
CW       = 30.0     # clamp depth front-to-back (30 mm wide clamp)
WALL     = 4.0      # clamp body wall thickness
JAW      = 22.0     # jaw / throat opening across the bar
BAR_R    = 10.0     # 20 mm oven handle radius
SCREW_D  = 5.0      # thumbscrew hole
RAIL_D   = 6.0      # rail diameter
RAIL_L   = 120.0    # forward projection of the rail
UPTURN   = 10.0     # upturned end
RAIL_Z   = 7.0      # rail axis height on the clamp front face
BEND_R   = 6.0      # bend radius of the upturn

CAV_H = 22.0                 # jaw height
FLOOR = -(BAR_R + 1.0)       # -11 : underside of the legs, 1 mm under the bar
H     = CAV_H + WALL         # 26 : overall clamp height

# ---------------- clamp body (C section, extruded along X) ----------------
outer  = cq.Solid.makeBox(L, CW, H, Vector(-L / 2, -CW / 2, FLOOR))
cavity = cq.Solid.makeBox(L, JAW, CAV_H, Vector(-L / 2, -JAW / 2, FLOOR))
body   = outer.cut(cavity)

# ---------------- 5 mm thumbscrew hole through the front wall ----------------
body = body.cut(
    cq.Solid.makeCylinder(SCREW_D / 2, 6.0, Vector(0, CW / 2 - WALL - 1.0, 0), Vector(0, 1, 0))
)

# ---------------- forward projecting rail with 10 mm upturn ----------------
y0        = CW / 2 - 2.0          # 13 : rail root embedded in the front wall
y_end     = CW / 2 + RAIL_L       # 135
arc_start = y_end - BEND_R
mid_u     = arc_start + BEND_R * 0.70710678
mid_v     = RAIL_Z + BEND_R * (1.0 - 0.70710678)

path = (
    cq.Workplane("YZ")
    .moveTo(y0, RAIL_Z)
    .lineTo(arc_start, RAIL_Z)
    .threePointArc((mid_u, mid_v), (y_end, RAIL_Z + BEND_R))
    .lineTo(y_end, RAIL_Z + UPTURN)
)
prof = cq.Workplane("XZ", origin=(0, y0, RAIL_Z)).circle(RAIL_D / 2)
rail = prof.sweep(path)

# ---------------- combine ----------------
result = cq.Workplane("XY").add(body).union(rail)

# blend the rail root into the clamp front face
result = result.edges(cq.selectors.NearestToPointSelector((0, CW / 2, RAIL_Z))).fillet(2.0)
result = result.val()