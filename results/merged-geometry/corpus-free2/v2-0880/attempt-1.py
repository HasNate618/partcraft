import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PLATE_X, PLATE_Y, PLATE_T = 76.0, 76.0, 8.0
CORNER_R = 12.0
HOLE_D, CBORE_D, CBORE_DEPTH, HOLE_XY = 4.5, 8.0, 4.4, 24.0

TUBE_OD, TUBE_ID = 30.0, 20.0
AXIS_LEN = 38.0        # socket tube length above the plate top plane, along the axis
SOCKET_DEPTH = 30.0    # how deep a 20 mm post sits in the socket
LEAD_D, LEAD_H = TUBE_ID + 2.4, 1.2   # lead-in step at the socket mouth
ANG = 45.0
EMBED = 2.0            # how far the tube root sinks into the plate

# ---------------- base plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_X, PLATE_Y, PLATE_T, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)
    .faces(">Z").workplane()
    .rect(2 * HOLE_XY, 2 * HOLE_XY, forConstruction=True).vertices()
    .cboreHole(HOLE_D, CBORE_D, CBORE_DEPTH)
)

# ---------------- 45 degree socket tube ----------------
# built along +Z in local coords, then tipped 45 deg toward +Y
tube = (
    cq.Workplane("XY")
    .circle(TUBE_OD / 2).extrude(AXIS_LEN + 12.0)
    .translate((0, 0, -12.0))                      # local z: -12 .. AXIS_LEN
    .faces(">Z").workplane()
    .circle(TUBE_ID / 2).cutBlind(-SOCKET_DEPTH)   # blind socket, floor at local z = 8
    .faces(">Z").workplane()
    .circle(LEAD_D / 2).cutBlind(-LEAD_H)          # lead-in step at the mouth
    .rotate((0, 0, 0), (1, 0, 0), -ANG)
    .translate((0, 0, PLATE_T))
)

# trim the over-long root flat, buried 2 mm inside the plate
cutter = (
    cq.Workplane("XY")
    .box(400, 400, 200, centered=(True, True, False))
    .translate((0, 0, -(200 - (PLATE_T - EMBED))))
)
tube = tube.cut(cutter)

result = plate.union(tube)