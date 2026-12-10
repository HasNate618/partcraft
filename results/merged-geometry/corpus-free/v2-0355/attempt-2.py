import cadquery as cq

# ---------- parameters ----------
PLATE_W, PLATE_T, PLATE_H = 70.0, 5.0, 100.0
CUP_OD, WALL, CUP_H = 65.0, 3.0, 85.0
R_OUT = CUP_OD / 2.0                 # 32.5
R_IN = R_OUT - WALL                  # 29.5
FLOOR = 4.0                          # cup bottom thickness
FR = 3.0                             # inner floor fillet radius
CUP_Y = 30.5                         # cup axis (cup back embedded 2 mm in plate)
SCREW_Z = [(50.0 - 30.0), (50.0 + 30.0)]   # 20 and 80  -> 60 mm apart
HOLE_D, CSK_D = 4.0, 8.0

# ---------- back plate : y -5..0, z 0..100 ----------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H).translate((0, -PLATE_T / 2.0, PLATE_H / 2.0))
plate = plate.edges("|Y").fillet(8.0)

# ---------- cup : revolved profile (r, z) ----------
arc_mid = (R_IN - FR + FR * 0.7071, FLOOR + FR - FR * 0.7071)
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_OUT, 0)
    .lineTo(R_OUT, CUP_H)
    .lineTo(R_IN, CUP_H)
    .lineTo(R_IN, FLOOR + FR)
    .threePointArc(arc_mid, (R_IN - FR, FLOOR))
    .lineTo(0, FLOOR)
    .close()
)
cup = profile.revolve(360.0, (0, 0), (0, 1)).faces(">Z").chamfer(0.8).translate((0, CUP_Y, 0))

body = plate.union(cup)

# ---------- countersunk screw holes (drilled from the room side, -Y) ----------
for z in SCREW_Z:
    shank = cq.Solid.makeCylinder(HOLE_D / 2.0, PLATE_T + 6.0, cq.Vector(0, 3.0, z), cq.Vector(0, -1, 0))
    csk = cq.Solid.makeCone(CSK_D / 2.0 + 2.0, HOLE_D / 2.0, 4.0,
                            cq.Vector(0, 2.0, z), cq.Vector(0, -1, 0))
    body = body.cut(cq.Workplane("XY").add(shank)).cut(cq.Workplane("XY").add(csk))

result = body