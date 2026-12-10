import cadquery as cq

# ---------------------------------------------------------------
# Wall-mounted razor hanger for the side of the bath.
# Printed flat on its back face (bed = wall plane), so every
# feature is a vertical extrusion: zero supports, zero overhangs.
#
# Coordinates used below:
#   x -> left/right across the wall
#   y -> up the wall (real-world "up" is +y)
#   z -> out from the wall (print direction)
# ---------------------------------------------------------------

PLATE_W = 60.0      # wall plate width
PLATE_H = 100.0     # wall plate height
PLATE_T = 6.0       # wall plate thickness

FORK_Y0 = 62.0      # bottom of fork fingers
FORK_Y1 = 80.0      # resting surface for the razor head
FORK_OUT = 36.0     # how far the fingers project out from the wall
FORK_GAP = 18.0     # clear gap between fingers (handle drops through)
FORK_W = 8.0        # width of each finger
FORK_TIP_Y = 72.0   # underside of finger at its outer tip (gusset taper)
FORK_LIP_Z = 32.0   # front lip starts here ...
FORK_LIP_Y = 84.0   # ... and rises 45 deg to here (stops the head sliding off)

SCREW_Y = (16.0, 86.0)

# ---- wall plate ----
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .translate((0.0, PLATE_H / 2.0, 0.0))
    .edges("|Z")
    .fillet(8.0)
)

# countersunk screw holes, top and bottom, on the centre line
plate = (
    plate.faces(">Z")
    .workplane()
    .pushPoints([(0.0, SCREW_Y[0]), (0.0, SCREW_Y[1])])
    .cboreHole(4.5, 9.0, 2.5)
)

# ---- fork fingers (razor hangs head-up, handle drops through the gap) ----
def finger(x0):
    prof = (
        cq.Workplane("YZ")
        .polyline(
            [
                (FORK_Y0, PLATE_T - 1.0),
                (FORK_Y1, PLATE_T - 1.0),
                (FORK_Y1, FORK_LIP_Z),
                (FORK_LIP_Y, FORK_OUT),
                (FORK_TIP_Y, FORK_OUT),
            ]
        )
        .close()
        .extrude(FORK_W)
    )
    return prof.translate((x0, 0.0, 0.0))

left = finger(-(FORK_GAP / 2.0 + FORK_W))
right = finger(FORK_GAP / 2.0)

result = plate.union(left).union(right)

# soften the outer edges of the resting pads so the head seats nicely
result = result.faces(">Y").edges("not |Z").fillet(1.5)

result = result.clean()