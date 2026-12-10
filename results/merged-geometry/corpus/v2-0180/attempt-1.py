import cadquery as cq

# ------------------------------------------------------------------
# Sink brush stand - revolved body
#   profile drawn in the XZ plane: local x = radius, local y = height
#   base plate : R45 x 4 thick  (90 mm dia)
#   cup wall   : shallow cone from the base flange to the 40 mm top
#   inner seat : 30 mm opening tapering to a 20 mm grip (15 mm taper)
# ------------------------------------------------------------------
prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(43, 0)                                # underside of base plate
    .threePointArc((44.414, 0.586), (45, 2))      # R2 round on base edge
    .lineTo(45, 3)                                # outer edge of base plate
    .threePointArc((44.707, 3.707), (44, 4))      # R1 round on flange top
    .lineTo(22.456, 4)                            # top face of base flange
    .threePointArc((18.06, 5.92), (16.47, 10.44)) # R6 concave blend into cup
    .lineTo(20, 58.5)                             # tapered outer wall
    .lineTo(12.84, 58.5)                          # top rim face
    .threePointArc((14.07, 57.86), (14.25, 56.48))# R1.5 round on top opening
    .lineTo(10, 45)                               # internal taper 30 -> 20 mm
    .lineTo(10, 6)                                # 20 mm grip bore
    .threePointArc((10.586, 4.586), (12, 4))      # R2 internal floor fillet
    .lineTo(0, 4)                                 # floor of the cup
    .close()
)
body = prof.revolve(360, (0, 0), (0, 1))

# ---- 3 mm rim bead (torus, crown at Z = 60) ----
bead = cq.Workplane("XZ").moveTo(20, 58.5).circle(1.5).revolve(360, (0, 0), (0, 1))
result = body.union(bead)

# ---- four 8 mm drainage slots, from the base up to 25 mm ----
slot = cq.Workplane("XY").moveTo(25, 0).rect(50, 8).extrude(21).translate((0, 0, 4))
cut = slot
for ang in (90, 180, 270):
    cut = cut.union(slot.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
result = result.cut(cut)

# ---- round the vertical edges of the slots ----
def slot_vert(e):
    bb = e.BoundingBox()
    c = e.Center()
    return bb.xlen < 1e-6 and bb.ylen < 1e-6 and 3.5 < c.z < 26.0

result = result.edges(slot_vert).fillet(1.0)

# ---- round the slot roofs (Z = 25) ----
def slot_roof(e):
    return abs(e.Center().z - 25.0) < 0.05

result = result.edges(slot_roof).fillet(1.0)

result = result.clean()