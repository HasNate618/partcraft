import cadquery as cq
import math

# --- Parameters (mm) -------------------------------------------------------
OUTER_R   = 45.0   # 90 mm diameter
HEIGHT    = 120.0  # overall height
WALL      = 2.0    # wall thickness  -> inner cavity radius 43
FLOOR     = 5.0    # floor thickness
RIM       = 10.0   # solid rim band at the very top
HOLE_R    = 9.0    # 18 mm holes
BOLT_R    = 30.0   # holes on a 30 mm radius
INNER_R   = OUTER_R - WALL

# --- Solid body ------------------------------------------------------------
body = cq.Workplane("XY").circle(OUTER_R).extrude(HEIGHT)

# --- Hollow out the interior (leaves 2 mm wall, 5 mm floor, 10 mm rim) -----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(INNER_R)
    .extrude(HEIGHT - FLOOR - RIM)
)
body = body.cut(cavity)

# --- Four 18 mm pen holes through the rim ---------------------------------
angles = [45, 135, 225, 315]
pts = [(BOLT_R * math.cos(math.radians(a)), BOLT_R * math.sin(math.radians(a))) for a in angles]

body = (
    body.faces(">Z").workplane()
    .pushPoints(pts)
    .circle(HOLE_R)
    .cutBlind(-RIM - 0.5)   # through the rim, just into the cavity
)

# --- Deburr the top outer edge (bottom stays dead flat for printing) -------
body = body.edges(cq.NearestToPointSelector((OUTER_R, 0, HEIGHT))).chamfer(1.0)

result = body.clean()