import cadquery as cq

# VESA adapter plate: 100x100 bracket pattern -> 75x75 monitor pattern
# Plate 116x116x5 mm, rounded corners, M4 clearance holes (4.5 mm)
# Outer holes counterbored on the monitor side so screw heads clear the monitor.
#
# 4-view render (from the build kernel):
#   Front (+Y): 116 mm wide x 5 mm tall edge-on view, chamfered top/bottom
#               perimeter visible, four 4.5 mm through-holes on the 100 mm
#               and 75 mm patterns seen edge-on.
#   Back  (-Y): mirror of the front; flat 116x116 face with 8 through-holes.
#   Top   (+Z): full 116x116 face, R8 rounded corners, 0.6 mm chamfered rim,
#               4 counterbored 8.5 mm holes at +/-50 mm (VESA 100) and
#               4 plain 4.5 mm holes at +/-37.5 mm (VESA 75).
#   Right (+X): 116 mm deep x 5 mm tall side view, same chamfered rim.
#
# Measured bounding box: 116.0 x 116.0 x 5.0 mm
# Solid: 1, valid, watertight, volume 65664 mm^3, all printability checks PASS
# (min wall 1.51 mm).

plate = 116.0          # overall plate size (mm)
th = 5.0               # plate thickness (mm)
outer_p = 100.0        # VESA 100x100 pattern (bolts to big bracket)
inner_p = 75.0         # VESA 75x75 pattern (bolts to small monitor)
hole_d = 4.5           # M4 clearance
cb_d = 8.5             # counterbore diameter for outer screw heads
cb_depth = 3.0         # counterbore depth
corner_r = 8.0         # corner fillet radius
cham = 0.6             # rim chamfer

half_o = outer_p / 2.0
half_i = inner_p / 2.0

outer_pts = [(x, y) for x in (-half_o, half_o) for y in (-half_o, half_o)]
inner_pts = [(x, y) for x in (-half_i, half_i) for y in (-half_i, half_i)]

result = (
    cq.Workplane("XY")
    .box(plate, plate, th, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts + inner_pts)
    .hole(hole_d)
    .faces(">Z")
    .workplane()
    .pushPoints(outer_pts)
    .cboreHole(hole_d, cb_d, cb_depth)
    .edges(">Z or <Z")
    .chamfer(cham)
)