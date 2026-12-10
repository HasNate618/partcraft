import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_D = 60.0     # mounting flange diameter
FLANGE_T = 4.0      # flange thickness
DOME_D   = 50.0     # dome diameter
DOME_H   = 25.0     # dome depth (hemisphere)
STEM_D   = 14.0     # stem (neck) diameter
STEM_H   = 3.0      # stem height: flange face -> dome underside
HOLE_D   = 4.0      # screw hole diameter
PITCH    = 40.0     # screw hole spacing

R_FLANGE = FLANGE_D / 2.0      # 30
R_DOME   = DOME_D / 2.0        # 25
R_STEM   = STEM_D / 2.0        # 7
BASE_Z   = FLANGE_T + STEM_H   # 7.0  dome underside plane
R_COVE   = STEM_H / 2.0        # 1.5  semicircular neck cove
K        = 0.7071067811865476

# ---------------- flange ----------------
flange = cq.Workplane("XY").circle(R_FLANGE).extrude(FLANGE_T)
# soften the top rim
flange = flange.edges(cq.selectors.NearestToPointSelector((R_FLANGE, 0, FLANGE_T))).fillet(1.5)

# ---------------- 3 mm tall stem ----------------
stem = (
    cq.Workplane("XY")
    .workplane(offset=FLANGE_T)
    .circle(R_STEM)
    .extrude(STEM_H)
)

# ---------------- dome: 50 dia x 25 deep hemisphere ----------------
sphere = cq.Workplane("XY", origin=(0, 0, BASE_Z)).sphere(R_DOME)
upper = cq.Workplane("XY", origin=(0, 0, BASE_Z)).box(
    DOME_D + 10, DOME_D + 10, 60, centered=(True, True, False)
)
dome = sphere.intersect(upper)

body = flange.union(stem).union(dome)

# ---------------- smooth bell-shaped neck (revolved cove ring) ----------------
cove = (
    cq.Workplane("XZ")
    .moveTo(R_STEM, FLANGE_T)
    .lineTo(R_STEM + R_COVE, FLANGE_T)
    .threePointArc(
        (R_STEM, FLANGE_T + R_COVE),
        (R_STEM + R_COVE, BASE_Z),
    )
    .lineTo(R_STEM, BASE_Z)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 0, 1))
)
body = body.union(cove)

# ---------------- two 4 mm screw holes ----------------
holes = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .pushPoints([(PITCH / 2, 0), (-PITCH / 2, 0)])
    .circle(HOLE_D / 2)
    .extrude(FLANGE_T + 2)
)

result = body.cut(holes).clean()