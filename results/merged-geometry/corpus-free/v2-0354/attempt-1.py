import cadquery as cq
import math

# ---- parameters -------------------------------------------------------------
HEIGHT      = 60.0   # overall height, flat base at z = 0, open top
ACROSS_FLAT = 90.0   # hexagon flat-to-flat
WALL        = 2.5    # wall and floor thickness
R_CORNER    = 3.0    # fillet radius on the outer vertical edges

R_OUT = (ACROSS_FLAT / 2.0) / math.cos(math.radians(30))   # circumradius (sharp)
AF_IN = ACROSS_FLAT - 2.0 * WALL                            # inner across-flats
R_IN  = (AF_IN / 2.0) / math.cos(math.radians(30))
R_CORNER_IN = R_CORNER - WALL                               # 0.5 mm after the 2.5 mm offset


def hex_pts(circumradius):
    # vertex at 30 deg -> one flat is normal to the X axis (across-flats along X)
    return [(circumradius * math.cos(math.radians(30 + 60 * i)),
             circumradius * math.sin(math.radians(30 + 60 * i))) for i in range(6)]


# ---- outer shell ------------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .polyline(hex_pts(R_OUT)).close()
    .extrude(HEIGHT)
    .edges("|Z").fillet(R_CORNER)
)

# ---- inner cavity (open top, 2.5 mm floor) ----------------------------------
inner = (
    cq.Workplane("XY")
    .polyline(hex_pts(R_IN)).close()
    .extrude(HEIGHT - WALL)
    .edges("|Z").fillet(R_CORNER_IN)
    .translate((0, 0, WALL))
)

result = outer.cut(inner)