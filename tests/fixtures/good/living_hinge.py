import cadquery as cq

# A living hinge: two 30 x 30 x 2 mm leaves joined by a 1.2 mm web, the thinnest section the print
# constraints allow. The web is what the wall probe has to find, and the leaf is what it must not
# mistake for the part's wall.
LEAF = 30.0
THICKNESS = 2.0
WEB = 1.2
GAP = WEB / 2

left = cq.Workplane("XY").box(LEAF, LEAF, THICKNESS).translate((-(LEAF / 2 + GAP), 0.0, 0.0))
right = cq.Workplane("XY").box(LEAF, LEAF, THICKNESS).translate((LEAF / 2 + GAP, 0.0, 0.0))
web = cq.Workplane("XY").box(GAP * 2, LEAF, WEB)

result = left.union(right).union(web)
