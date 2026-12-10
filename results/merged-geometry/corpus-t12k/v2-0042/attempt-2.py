import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_D = 60.0     # mounting flange diameter
FLANGE_T = 4.0      # flange thickness
DOME_D   = 50.0     # dome diameter
DOME_H   = 25.0     # dome depth (hemisphere)
STEM_D   = 14.0     # stem diameter
STEM_H   = 3.0      # stem height (flange face -> dome base)
HOLE_D   = 4.0      # screw hole diameter
PITCH    = 40.0     # screw hole spacing

R_FLANGE = FLANGE_D / 2.0      # 30
R_DOME   = DOME_D / 2.0        # 25
R_STEM   = STEM_D / 2.0        # 7
BASE_Z   = FLANGE_T + STEM_H   # 7.0  (dome underside plane)
K        = 0.7071067811865476

R_RIM = 1.5     # flange top rim round
R_NK  = 1.2     # neck blend radius (both ends)

# ---------------- single revolved profile ----------------
#  ... all coordinates are (radius, height) in the XZ workplane
p = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(R_FLANGE, 0.0)                       # flange bottom
    .lineTo(R_FLANGE, FLANGE_T - R_RIM)          # flange wall
    # rounded outer top rim (convex)
    .threePointArc(
        (R_FLANGE - R_RIM + R_RIM * K, FLANGE_T - R_RIM + R_RIM * K),
        (R_FLANGE - R_RIM, FLANGE_T),
    )
    .lineTo(R_STEM + R_NK, FLANGE_T)             # flange top face
    # concave blend: flange face -> stem wall
    .threePointArc(
        (R_STEM + R_NK - R_NK * K, FLANGE_T + R_NK - R_NK * K),
        (R_STEM, FLANGE_T + R_NK),
    )
    .lineTo(R_STEM, BASE_Z - R_NK)               # stem wall
    # concave blend: stem wall -> dome underside
    .threePointArc(
        (R_STEM + R_NK - R_NK * K, BASE_Z - R_NK + R_NK * K),
        (R_STEM + R_NK, BASE_Z),
    )
    .lineTo(R_DOME, BASE_Z)                      # dome underside
    # 50 mm dia x 25 mm deep dome
    .threePointArc(
        (R_DOME * K, BASE_Z + R_DOME * K),
        (0.0, BASE_Z + R_DOME),
    )
    .lineTo(0.0, 0.0)
    .close()
)

body = p.revolve(360.0, (0, 0, 0), (0, 0, 1))

# ---------------- two 4 mm screw holes ----------------
holes = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .pushPoints([(PITCH / 2, 0), (-PITCH / 2, 0)])
    .circle(HOLE_D / 2)
    .extrude(FLANGE_T + 2)
)

result = body.cut(holes).clean()