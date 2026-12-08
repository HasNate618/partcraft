import cadquery as cq
import math

# Angled desk pen cup
# Oval footprint 78 (X, width) x 62 (Y, depth) mm, wall 2.4 mm, floor 2.4 mm.
# Front rim (y = -31) stands 55 mm tall, back rim (y = +31) stands 95 mm tall,
# top edge is a single angled plane between them.
# Internal divider (2.4 mm) leaves a 26 mm wide slot at the front for a ruler.
# A 12 mm deep, 10 mm wide flat-bottomed pencil rest is cut into the front rim.

W, D = 78.0, 62.0          # footprint width x depth
wall = 2.4                 # wall and floor thickness
h_front, h_back = 55.0, 95.0
slot_w = 26.0              # ruler slot width
groove_w = 10.0            # pencil flat width (fits a standard pencil)
groove_depth = 12.0        # pencil flat depth below front rim

# Outer body, extruded to full back height
outer = cq.Workplane("XY").ellipse(W / 2, D / 2).extrude(h_back)

# Inner cavity, offset by wall thickness, starting at floor level
inner = (
    cq.Workplane("XY")
    .workplane(offset=wall)
    .ellipse(W / 2 - wall, D / 2 - wall)
    .extrude(h_back)
)

# Angled top cutter: plane through (y=-D/2, z=h_front) and (y=+D/2, z=h_back)
slope = (h_back - h_front) / D
alpha = math.degrees(math.atan(slope))
intercept = h_front + (D / 2) * slope
cutter = (
    cq.Workplane("XY")
    .box(300, 300, 150, centered=(True, True, False))
    .rotate((0, 0, 0), (1, 0, 0), alpha)
    .translate((0, 0, intercept))
)

cup = outer.cut(inner).cut(cutter)

# Cavity trimmed by the angled plane, used to shape the divider
cavity = inner.cut(cutter)

# Divider: 2.4 mm plate whose front face sits slot_w behind the inner front wall
inner_front_y = -(D / 2 - wall)          # -28.6
div_front_y = inner_front_y + slot_w     # -2.6
divider = (
    cq.Workplane("XY")
    .box(200, wall, 150, centered=(True, True, False))
    .translate((0, div_front_y + wall / 2, wall))
    .intersect(cavity)
)
cup = cup.union(divider)

# Pencil flat: flat-bottomed groove 12 mm deep cut into the front rim
groove = (
    cq.Workplane("XY")
    .box(groove_w, 20, 20, centered=(True, True, False))
    .translate((0, -(D / 2 + 4), h_front - groove_depth))
)
cup = cup.cut(groove)

result = cup