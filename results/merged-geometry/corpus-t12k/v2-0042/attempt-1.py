import cadquery as cq

# ---------------- parameters (mm) ----------------
FLANGE_D = 60.0     # mounting flange diameter
FLANGE_T = 4.0      # flange thickness
DOME_D   = 50.0     # dome diameter
DOME_H   = 25.0     # dome depth / height
STEM_D   = 14.0     # stem diameter
STEM_H   = 3.0      # stem height (flange face -> dome base)
HOLE_D   = 4.0      # screw hole diameter
PITCH    = 40.0     # screw hole spacing

BASE_Z = FLANGE_T + STEM_H          # dome base plane = 7.0
R_DOME = DOME_D / 2.0               # 25
K = 0.7071067811865476

# ---------------- mounting flange ----------------
flange = cq.Workplane("XY").circle(FLANGE_D / 2).extrude(FLANGE_T)

# ---------------- 3 mm stem ----------------
stem = (
    cq.Workplane("XY")
    .workplane(offset=FLANGE_T)
    .circle(STEM_D / 2)
    .extrude(STEM_H)
)
body = flange.union(stem)

# soft concave fillet where the stem grows out of the flange
body = body.edges(
    cq.selectors.NearestToPointSelector((STEM_D / 2, 0, FLANGE_T))
).fillet(2.0)

# ---------------- dome (50 dia, 25 deep hemisphere) ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(R_DOME, BASE_Z)
    .threePointArc((R_DOME * K, BASE_Z + R_DOME * K), (0.0, BASE_Z + R_DOME))
    .lineTo(0.0, BASE_Z)
    .close()
)
dome = profile.revolve(360.0, (0, 0, 0), (0, 0, 1))
body = body.union(dome)

# blend the dome underside into the stem
body = body.edges(
    cq.selectors.NearestToPointSelector((STEM_D / 2, 0, BASE_Z))
).fillet(2.0)

# ---------------- two 4 mm screw holes ----------------
holes = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .pushPoints([(PITCH / 2, 0), (-PITCH / 2, 0)])
    .circle(HOLE_D / 2)
    .extrude(FLANGE_T + 2)
)
result = body.cut(holes).clean()