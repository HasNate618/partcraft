import cadquery as cq
from math import tan, radians

# ---------------- parameters (mm) ----------------
WIDTH   = 80.0    # plate / shelf width
THK     = 6.0     # material thickness
PLATE_H = 150.0   # vertical wall plate height
DEPTH   = 120.0   # shelf depth from the wall face
LIP_H   = 20.0    # front lip height above the shelf top
HOLE_D  = 4.5     # countersunk clearance hole (M4)
CSK_D   = 9.4     # countersink head diameter
CSK_ANG = 90.0    # countersink included angle

csk_depth = (CSK_D - HOLE_D) / 2.0 / tan(radians(CSK_ANG / 2.0))   # 2.45 mm

# ---------------- L-shaped body ----------------
plate = cq.Workplane("XY").box(WIDTH, THK, PLATE_H, centered=(True, False, False))
shelf = cq.Workplane("XY").box(WIDTH, DEPTH, THK, centered=(True, False, False))
lip   = (cq.Workplane("XY")
         .box(WIDTH, THK, LIP_H, centered=(True, False, False))
         .translate((0, DEPTH - THK, THK)))
body = plate.union(shelf).union(lip)

# soften the two internal corners (plate/shelf and shelf/lip) with R3 fillets
inner_corners = body.edges("|X").filter(
    lambda e: abs(e.Center().z - THK) < 1e-6
    and (abs(e.Center().y - THK) < 1e-6
         or abs(e.Center().y - (DEPTH - THK)) < 1e-6))
body = body.fillet(3.0, inner_corners)

# ---------------- countersunk mounting holes ----------------
# 100 mm apart, centred on the 150 mm plate -> Z = 25 and Z = 125
cutters = None
for z in (PLATE_H / 2 - 50.0, PLATE_H / 2 + 50.0):
    thru = cq.Workplane("XY").add(
        cq.Solid.makeCylinder(HOLE_D / 2.0, 30.0,
                              cq.Vector(0, -10.0, z), cq.Vector(0, 1, 0)))
    csk = cq.Workplane("XY").add(
        cq.Solid.makeCone(HOLE_D / 2.0, CSK_D / 2.0, csk_depth,
                          cq.Vector(0, THK - csk_depth, z), cq.Vector(0, 1, 0)))
    pair = thru.union(csk)
    cutters = pair if cutters is None else cutters.union(pair)

result = body.cut(cutters)