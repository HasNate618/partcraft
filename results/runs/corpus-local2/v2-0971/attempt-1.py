import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_L = 72.0      # base plate length (X)
PLATE_W = 56.0      # base plate width  (Y)
PLATE_T = 6.0       # base plate thickness
CORNER_R = 8.0      # plate corner radius

BOSS_H = 36.0       # socket height above plate
R_BOT  = 20.0       # socket outer radius at plate
R_TOP  = 14.0       # socket outer radius at top (tapered -> prints w/o support)
BORE_D = 16.2       # post bore (16 mm post, slip fit)

BOLT_D  = 4.5       # M4 clearance
CBORE_D = 8.5       # socket-head counterbore
CBORE_DEPTH = 4.0
BOLT_POS = [(26.0, 18.0), (-26.0, 18.0), (26.0, -18.0), (-26.0, -18.0)]

SET_D = 4.5         # M5 thread-forming set screw pilot
SET_Z = 32.0        # height of set screw above plate bottom

# ---------------- base plate ----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
    .edges("|Z")
    .fillet(CORNER_R)
)

# counterbored bolt-down holes
plate = (
    plate.faces(">Z").workplane()
    .pushPoints(BOLT_POS)
    .cboreHole(BOLT_D, CBORE_D, CBORE_DEPTH)
)

# ---------------- socket boss ----------------
boss = cq.Workplane(obj=cq.Solid.makeCone(R_BOT, R_TOP, BOSS_H, cq.Vector(0, 0, PLATE_T)))
result = plate.union(boss)

# soften the boss / plate junction
result = result.edges(cq.selectors.NearestToPointSelector((R_BOT, 0, PLATE_T))).fillet(3.0)

# ---------------- post bore (blind, post rests on plate) ----------------
result = result.cut(
    cq.Workplane("XY")
    .workplane(offset=PLATE_T - 0.5)
    .circle(BORE_D / 2.0)
    .extrude(BOSS_H + 1.0)
)

# lead-in chamfer at bore mouth
result = result.cut(
    cq.Workplane(obj=cq.Solid.makeCone(
        BORE_D / 2.0, BORE_D / 2.0 + 1.6, 2.2,
        cq.Vector(0, 0, PLATE_T + BOSS_H - 2.2)))
)

# ---------------- radial set screw hole ----------------
result = result.cut(
    cq.Workplane(obj=cq.Solid.makeCylinder(
        SET_D / 2.0, 13.0,
        cq.Vector(0, R_BOT + 2.0, SET_Z),
        cq.Vector(0, -1, 0)))
)

result = result.clean()