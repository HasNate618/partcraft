import cadquery as cq

# Utensil crock: ~95 mm outer diameter, 130 mm tall, 3 mm wall.
# Solid 4 mm base plate raised 2 mm off the counter by an outer foot ring,
# so it drips onto a tray. Base plate has 8 radial drainage slots plus a
# central drain hole.

outer_r = 47.5          # outer radius
wall = 3.0              # side wall thickness
inner_r = outer_r - wall
height = 130.0          # overall height
base_t = 4.0            # base plate thickness
foot_h = 2.0            # foot ring height (lifts crock off counter)
foot_w = 7.0            # foot ring width

# Main body: solid cylinder, hollowed from base plate top upward
body = cq.Workplane("XY").circle(outer_r).extrude(height)
cavity = cq.Workplane("XY").workplane(offset=base_t).circle(inner_r).extrude(height)
body = body.cut(cavity)

# Foot ring: annular recess under the base plate leaves a rim on the counter
recess = cq.Workplane("XY").circle(outer_r).circle(outer_r - foot_w).extrude(foot_h)
body = body.cut(recess)

# 8 radial drainage slots through the base plate (length 26, width 6,
# centered at radius 25 so they span r = 12..38, clear of the foot ring)
slot_len, slot_w, slot_r = 26.0, 6.0, 25.0
for i in range(8):
    s = (cq.Workplane("XY")
         .slot2D(slot_len, slot_w)
         .extrude(base_t + 2)
         .translate((slot_r, 0, -1))
         .rotate((0, 0, 0), (0, 0, 1), i * 45))
    body = body.cut(s)

# Central drain hole
body = body.cut(cq.Workplane("XY").workplane(offset=-1).circle(4).extrude(base_t + 2))

# Soften the top rim
body = body.faces(">Z").edges().chamfer(0.8)

result = body