import cadquery as cq

R_OUT = 35.0
R_IN = 32.0
CUP_H = 80.0
FLOOR = 3.0
FLANGE_W = 60.0
FLANGE_D = 40.0
FLANGE_T = 6.0
Y_BACK = -70.0
Y_FRONT = -30.0
Y_CENTER = (Y_BACK + Y_FRONT) / 2.0
TOP_Z = CUP_H + FLANGE_T          # 86
RAMP_K = 10.0                     # ramp plane: y + z = 10  (45 deg, through (Y_BACK, 80))

# ---------------- cup blank ----------------
cup = cq.Workplane("XY").circle(R_OUT).extrude(CUP_H)

# ---------------- rear bracket: flange + 45 deg wedge ----------------
plan = (
    cq.Workplane("XY")
    .box(FLANGE_W, FLANGE_D, TOP_Z, centered=(True, True, False))
    .translate((0.0, Y_CENTER, 0.0))
)
plan = plan.edges("|Z").fillet(6.0)

# half-space to remove: everything below the 45 deg ramp plane
cut_profile = (
    cq.Workplane("YZ")
    .polyline([
        (Y_FRONT, RAMP_K - Y_FRONT),
        (-1000.0, 1010.0),
        (-1000.0, -1000.0),
        (Y_FRONT, -1000.0),
    ])
    .close()
)
cut_prism = cut_profile.extrude(2000.0).translate((-1000.0, 0.0, 0.0))

rear = plan.cut(cut_prism)

# ---------------- assemble ----------------
part = cup.union(rear)

# hollow the cup (also trims the flange lip back to the bore)
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(R_IN)
    .extrude(TOP_Z + 20.0)
)
part = part.cut(cavity)

# ---------------- mounting holes: 2 x 4 mm, 30 mm apart ----------------
pts = [(-15.0, -52.0), (15.0, -52.0)]

# counterbore for screw head (from the sloped underside up to a flat seat)
part = part.cut(
    cq.Workplane("XY").workplane(offset=55.0).pushPoints(pts).circle(4.0).extrude(18.0)
)
# clearance through hole
part = part.cut(
    cq.Workplane("XY").workplane(offset=73.0).pushPoints(pts).circle(2.0).extrude(30.0)
)

result = part