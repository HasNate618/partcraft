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

# ---- four 8 mm drainage slots, from the base up 25 mm ----
slot = cq.Workplane("XY").moveTo(25, 0).rect(50, 8).extrude(21).translate((0, 0, 4))
cut = slot
for ang in (90, 180, 270):
    cut = cut.union(slot.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
result = result.cut(cut).clean()

# ---- 3 mm rim bead (torus, crown at Z = 60) ----
bead = cq.Workplane("XZ").moveTo(20, 58.5).circle(1.5).revolve(360, (0, 0), (0, 1))
result = result.union(bead)


class SlotEdges(cq.selectors.Selector):
    """pick the edges belonging to the four drainage slots"""

    def __init__(self, kind):
        self.kind = kind

    def filter(self, objectList):
        found = []
        for e in objectList:
            bb = e.BoundingBox()
            c = e.Center()
            vertical = bb.xlen < 1e-6 and bb.ylen < 1e-6
            if self.kind == "vert" and vertical and 3.5 < c.z < 26.0:
                found.append(e)
            elif self.kind == "roof" and abs(c.z - 25.0) < 0.05 and not vertical:
                found.append(e)
        return found


result = result.edges(SlotEdges("roof")).fillet(1.0)
result = result.edges(SlotEdges("vert")).fillet(1.0)
result = result.clean()