import cadquery as cq

# T-shaped bracket: crossbar bolts under/against a cross rail,
# arm bolts down onto the top of an upright post, central rib gusset adds stiffness.
# All dimensions in mm. Prints flat on the bed, no supports needed.

bar_l, bar_w, th = 120.0, 40.0, 10.0    # crossbar length (X), width (Y), thickness (Z)
arm_l, arm_w = 70.0, 40.0               # arm length (Y) beyond bar face, width (X)
rib_t, rib_h, rib_run = 8.0, 35.0, 40.0 # rib thickness (X), height above arm, run along arm
rail_hole_d = 7.0                       # M6 clearance holes for cross rail (2x through bar)
post_hole_d = 7.0                       # M6 clearance holes for post (2x through arm)

# Crossbar: centred on origin, top face at z = th
bar = cq.Workplane("XY").box(bar_l, bar_w, th, centered=(True, True, False))

# Arm: extends in +Y from the bar face (y = bar_w/2) to y = bar_w/2 + arm_l
arm = (cq.Workplane("XY")
       .box(arm_w, arm_l, th, centered=(True, False, False))
       .translate((0, bar_w / 2.0, 0)))

# Central rib: triangular gusset in the mid-plane (x = 0), from the bar face
# up the back and down along the top of the arm.
rib = (cq.Workplane("YZ")
       .polyline([(bar_w / 2.0, th),
                  (bar_w / 2.0 + rib_run, th),
                  (bar_w / 2.0, th + rib_h)])
       .close()
       .extrude(rib_t)
       .translate((-rib_t / 2.0, 0, 0)))

result = bar.union(arm).union(rib)

# Fillet the two concave corners where arm meets crossbar (vertical edges)
result = result.edges(
    cq.selectors.BoxSelector((-25, bar_w / 2.0 - 5, -1), (25, bar_w / 2.0 + 5, th + 1))
).fillet(5.0)

# Cross-rail holes: two vertical through-holes in the crossbar at x = +/-40
result = (result.faces(">Z").workplane(origin=(0, 0, th))
          .pushPoints([(-40, 0), (40, 0)])
          .hole(rail_hole_d))

# Post holes: two vertical through-holes in the arm beyond the rib
result = (result.faces(">Z").workplane(origin=(0, 0, th))
          .pushPoints([(0, bar_w / 2.0 + 48), (0, bar_w / 2.0 + 62)])
          .hole(post_hole_d))

bb = result.val().BoundingBox()
print("valid:", result.val().isValid())
print("bbox X: %.2f  Y: %.2f  Z: %.2f" % (bb.xlen, bb.ylen, bb.zlen))
print("bbox min: (%.2f, %.2f, %.2f)  max: (%.2f, %.2f, %.2f)" % (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax))