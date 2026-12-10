import cadquery as cq

W     = 300.0   # backplate width  (X)
H     = 100.0   # backplate height (Z)
T     = 4.0     # wall thickness everywhere
D     = 90.0    # shelf depth measured along the slope
LIP   = 20.0    # front lip height above shelf surface
ANG   = 10.0    # shelf up-tilt
H1    = 15.0    # lower shelf attach height
H2    = 60.0    # upper shelf attach height
HOLE_D = 5.0

# ---- backplate: x 0..300, y -4..0, z 0..100 -------------------------------
back = cq.Workplane("XY").box(W, T, H, centered=False).translate((0, -T, 0))

# ---- one shelf: L-profile (shelf plate + front lip) extruded across width,
#      then tilted 10 deg up about its back edge and raised to height h.
def shelf(h):
    prof = (cq.Workplane("YZ")
            .polyline([(-2.0, 0.0),        # top surface, tucked 2 mm into backplate
                       (D - T, 0.0),       # top surface to lip inner face
                       (D - T, LIP),       # lip inner face up
                       (D, LIP),           # lip top (4 mm thick)
                       (D, -T),            # lip outer face down past shelf bottom
                       (-2.0, -T)])        # shelf underside back
            .close()
            .extrude(W))
    return prof.rotate((0, 0, 0), (1, 0, 0), ANG).translate((0, 0, h))

rack = back.union(shelf(H1)).union(shelf(H2))

# ---- 5 mm mounting holes through the backplate ----------------------------
def hole_cutter(x, z):
    return (cq.Workplane("XY").center(x, 0).circle(HOLE_D / 2.0).extrude(30)
            .rotate((0, 0, 0), (1, 0, 0), 90)      # cylinder now points -Y
            .translate((0, 10, z)))

rack = rack.cut(hole_cutter(30.0, 88.0)).cut(hole_cutter(W - 30.0, 88.0))

# print pose: backplate flat on the bed, shelves standing up
result = rack.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, T)).val().scale(0.8)