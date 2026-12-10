import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 90.0, 70.0, 6.0
CORNER_R = 10.0
# screw holes placed diagonally so the coil never covers them
SCREW_PTS = [(34.0, 24.0), (-34.0, -24.0)]
SCREW_D, CSK_D = 4.5, 9.0

SPOOL_D = 30.0
WIND_LEN = 58.0                       # width available for the coil
SPOOL_TOP = PLATE_T + WIND_LEN        # 64.0

FLANGE_D = 70.0
FLANGE_R = FLANGE_D / 2.0             # 35.0
CONE_H = FLANGE_R - SPOOL_D / 2.0     # 20.0 -> 45 deg, stays self-supporting
FLANGE_Z0 = SPOOL_TOP + CONE_H        # 84.0
FLANGE_T = 7.0
TOTAL_H = FLANGE_Z0 + FLANGE_T        # 91.0

# ---------------- wall plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Z")
    .fillet(CORNER_R)
)
plate = (
    plate.faces(">Z")
    .workplane()
    .pushPoints(SCREW_PTS)
    .cskHole(SCREW_D, CSK_D, 90)
)

# ---------------- spool ----------------
spool = (
    cq.Workplane("XY")
    .workplane(offset=PLATE_T)
    .circle(SPOOL_D / 2.0)
    .extrude(WIND_LEN)
)

# ---------------- 45 deg lead-in cone (no supports needed) ----------------
cone = cq.Workplane("XY").add(
    cq.Solid.makeCone(SPOOL_D / 2.0, FLANGE_R, CONE_H, cq.Vector(0, 0, SPOOL_TOP))
)

# ---------------- outer retaining flange ----------------
flange = (
    cq.Workplane("XY")
    .workplane(offset=FLANGE_Z0)
    .circle(FLANGE_R)
    .extrude(FLANGE_T)
)

result = plate.union(spool).union(cone).union(flange)

# soft edge on the outer rim
result = result.edges(">Z").fillet(2.0)

# ---------------- jam groove for the lead end ----------------
groove = cq.Solid.makeBox(20.0, 6.5, 15.0, cq.Vector(18.0, -3.25, 80.0))
result = result.cut(groove)

# ---------------- clip parking holes -----------------
clip_holes = (
    cq.Workplane("XY")
    .workplane(offset=FLANGE_Z0 - 1.0)
    .pushPoints([(0.0, 27.0), (0.0, -27.0)])
    .circle(3.5)
    .extrude(FLANGE_T + 2.0)
)
result = result.cut(clip_holes)

result = result.clean()