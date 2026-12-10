import cadquery as cq

# ---- parameters -------------------------------------------------------
L      = 100.0   # arm length (both arms)
W      = 30.0    # arm width
T      = 6.0     # plate thickness
G      = 40.0    # gusset triangle leg length (from inner corner)
D_HOLE = 4.5     # clearance hole for M4
D_CSK  = 9.0     # countersink head diameter
A_CSK  = 90.0    # countersink included angle (deg)
EDGE   = 20.0    # hole centre distance from each free end
AXIS   = W / 2.0 # hole line: centre of the 30 mm arm

# ---- outline: L-shape with 40 mm right-triangle gusset ----------------
# outer corner at origin, arms along +X and +Y
outline = [
    (0, 0),
    (L, 0),
    (L, W),              # end of X arm
    (W + G, W),          # along inner edge of X arm to gusset leg
    (W, W + G),          # hypotenuse of the 40 mm gusset
    (W, L),              # along inner edge of Y arm
    (0, L),              # end of Y arm
]

holes = [
    (EDGE,       AXIS),        # X arm, near end
    (L - EDGE,   AXIS),        # X arm, far end
    (AXIS,       EDGE),        # Y arm, near end
    (AXIS,       L - EDGE),    # Y arm, far end
]

part = (
    cq.Workplane("XY")
      .polyline(outline)
      .close()
      .extrude(T)
)

# ---- four countersunk holes, cut from the top face ---------------------
part = (
    part
    .workplane(offset=T)          # plane at z = T, same x/y axes as global
    .pushPoints(holes)
    .cskHole(D_HOLE, D_CSK, A_CSK)
)

result = part