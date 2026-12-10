import cadquery as cq

# ---------------- parameters (mm) ----------------
LENGTH   = 110.0   # X - overall length
WIDTH    = 60.0    # Y - overall width
DEPTH    = 45.0    # Z - overall depth
WALL     = 3.0     # uniform wall thickness
CORNER_R = 10.0    # 10 mm radius on the vertical corners
ROOF_R   = 8.0     # softened closed-end / roof perimeter
CAV_D    = 25.0    # 25 mm internal cavity that clears the handle

# ---------------- outer envelope ----------------
body = (
    cq.Workplane("XY")
    .box(LENGTH, WIDTH, DEPTH, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)      # 10 mm vertical corner radii
    .edges(">Z").fillet(ROOF_R)        # no sharp edges around the closed end
)

# ---------------- hollow it out ----------------
# open face at Z = 0 (the side that is pressed against the door), 3 mm walls
body = body.faces("<Z").shell(-WALL)

# ---------------- 25 mm internal cavity for the handle ----------------
# 25 mm bore through the closed working face: the handle / spindle tip
# protrudes into it, giving positive clearance and a vent while painting.
body = body.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(CAV_D / 2.0).extrude(DEPTH + 2.0)
)

result = body