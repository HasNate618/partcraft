import cadquery as cq

# ------------------------------------------------------------------
# Sink brush stand
#   base plate : R45 x 4 mm thick (90 mm dia)
#   cup wall   : shallow cone up to a 40 mm top, 60 mm overall height
#   inner seat : 30 mm opening tapering to a 20 mm grip (15 mm taper)
# ------------------------------------------------------------------
prof = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(43, 0)                                 # underside of base plate
    .threePointArc((44.414, 0.586), (45, 2))       # R2 round on base edge
    .lineTo(45, 3)                                 # outer edge of base plate
    .threePointArc((44.707, 3.707), (44, 4))       # R1 round on flange top
    .lineTo(22.456, 4)                             # top face of base flange
    .threePointArc((18.06, 5.92), (16.47, 10.44))  # R6 blend into the cup
    .lineTo(20, 58.5)                              # tapered outer wall
    .lineTo(12.84, 58.5)                           # top rim face
    .threePointArc((14.07, 57.86), (14.25, 56.48)) # R1.5 round on the opening
    .lineTo(10, 45)                                # internal taper 30 -> 20 mm
    .lineTo(10, 6)                                 # 20 mm grip bore
    .threePointArc((10.586, 4.586), (12, 4))       # R2 internal floor fillet
    .lineTo(0, 4)                                  # floor of the cup
    .close()
)
result = prof.revolve(360, (0, 0), (0, 1))

# ---- drainage slot cutter -----------------------------------------
# cross-section drawn in YZ (local u = Y, local v = Z), extruded along +X:
#   8 mm wide, floor at Z = 4, roof at Z = 25,
#   top corners R1.5 and bottom corners R1 so the notch is born rounded
slot = (
    cq.Workplane("YZ")
    .moveTo(-3, 4)
    .lineTo(3, 4)
    .threePointArc((3.707, 4.293), (4, 5))         # R1 base fillet, +Y side
    .lineTo(4, 23.5)
    .threePointArc((3.561, 24.561), (2.5, 25))     # R1.5 roof round, +Y side
    .lineTo(-2.5, 25)
    .threePointArc((-3.561, 24.561), (-4, 23.5))   # R1.5 roof round, -Y side
    .lineTo(-4, 5)
    .threePointArc((-3.707, 4.293), (-3, 4))       # R1 base fillet, -Y side
    .close()
    .extrude(50)
)
cut = slot
for ang in (90, 180, 270):
    cut = cut.union(slot.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
result = result.cut(cut).clean()

# ---- 3 mm rim bead (torus, crown at Z = 60) ----
bead = cq.Workplane("XZ").moveTo(20, 58.5).circle(1.5).revolve(360, (0, 0), (0, 1))
result = result.union(bead)


class SlotEdges(cq.selectors.Selector):
    """the long vertical-ish corner edges of the four slots"""

    def filter(self, objectList):
        found = []
        for e in objectList:
            bb = e.BoundingBox()
            c = e.Center()
            if bb.ylen < 1e-6 and bb.zlen > 2.0 and 3.5 < c.z < 26.0:
                found.append(e)
        return found


result = result.edges(SlotEdges()).fillet(1.0)
result = result.clean()