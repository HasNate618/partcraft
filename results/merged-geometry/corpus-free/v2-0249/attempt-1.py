import cadquery as cq
import math

# ---- parameters (mm) -------------------------------------------------
ACROSS_FLATS = 70.0     # hex across flats
HEIGHT       = 100.0
WALL         = 2.5
FLOOR        = 3.0
R_VERT       = 4.0      # radius on the 6 vertical outside edges
RIM_CHAMFER  = 2.0      # chamfer on the top rim

# circumradius of a hexagon from its across-flats dimension
R_OUT = (ACROSS_FLATS / 2.0) / math.cos(math.radians(30.0))
R_IN  = ((ACROSS_FLATS / 2.0) - WALL) / math.cos(math.radians(30.0))
R_IN_VERT = R_VERT - WALL            # 1.5 -> inner corner is the offset of the outer one

# ---- outer body ------------------------------------------------------
outer = (
    cq.Workplane("XY")
    .polygon(6, 2.0 * R_OUT)
    .extrude(HEIGHT)
)
outer = outer.edges("|Z").fillet(R_VERT)

# chamfer the outer top rim loop (6 flats + 6 corner arcs) before hollowing
outer = outer.faces(">Z").edges().chamfer(RIM_CHAMFER)

# ---- cavity ----------------------------------------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .polygon(6, 2.0 * R_IN)
    .extrude(HEIGHT + 5.0)
)
cavity = cavity.edges("|Z").fillet(R_IN_VERT)

result = outer.cut(cavity)

result = result.clean()