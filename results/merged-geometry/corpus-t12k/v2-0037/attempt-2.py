import cadquery as cq

# ---------------------------------------------------------------
# Bin lid clamp  (C-clamp that squeezes the lid skirt down onto
# the bin rim; tightened with one standard M6 bolt + nut)
#   X = depth (0 = outer face of spine, +X reaches in over the lid)
#   Z = up
#   Y = width of the part
# ---------------------------------------------------------------
W        = 40.0     # width
SPINE_T  =  9.0     # spine (outer wall) thickness
JAW_L    = 34.0     # how far the jaws reach in over the lid / under the rim
BJ_T     =  4.0     # bottom jaw thickness (thin so it slides into a tight lip)
TJ_T     =  7.0     # top jaw thickness
GAP      = 20.0     # clear opening between the jaws
SCREW_X  = 24.0     # bolt axis position
H        = BJ_T + GAP + TJ_T          # 30 overall height

# ---- side profile of the C -----------------------------------
pts = [
    (0.0,            0.0),
    (JAW_L,          0.0),
    (JAW_L,          BJ_T),
    (SPINE_T,        BJ_T),
    (SPINE_T,        BJ_T + GAP),
    (JAW_L,          BJ_T + GAP),
    (JAW_L,          H),
    (0.0,            H),
]

part = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W)                 # extrudes towards -Y
    .translate((0, W / 2.0, 0)) # centre on Y
)

# soften every profile edge (all edges running along Y)
try:
    part = part.edges("|Y").fillet(1.2)
except Exception:
    pass

# ---- boss around the clamping bolt ---------------------------
boss = (
    cq.Workplane("XY")
    .workplane(offset=H)
    .center(SCREW_X, 0)
    .circle(8.0)
    .extrude(4.0)
)
part = part.union(boss)

# ---- hex nut trap in the underside of the top jaw ------------
nut_pocket = (
    cq.Workplane("XY")
    .workplane(offset=BJ_T + GAP - 0.1)
    .center(SCREW_X, 0)
    .polygon(6, 11.8)           # 10.2 mm across flats for an M6 nut
    .extrude(3.1)
)
part = part.cut(nut_pocket)

# ---- bolt clearance hole -------------------------------------
hole = (
    cq.Workplane("XY")
    .workplane(offset=BJ_T + GAP - 1.0)
    .center(SCREW_X, 0)
    .circle(3.3)                # 6.6 mm clearance for M6
    .extrude(TJ_T + 6.0)
)
part = part.cut(hole)

result = part