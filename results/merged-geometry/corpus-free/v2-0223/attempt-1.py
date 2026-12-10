import cadquery as cq

# ---------- parameters (mm) ----------
R_OUT   = 38.0      # cup outer radius (76 dia)
WALL    = 3.0
H_CUP   = 115.0
T_BOT   = 4.0
BACK_Y  = -26.0     # flat back plane against the plate
PLATE_W = 54.0
PLATE_T = 6.0       # plate thickness toward the wall
PLATE_TOP = 152.0   # plate rises above the rim for screw access
SCREW_X = 17.0
SCREW_Z = 134.0

def cutter_box(y0):
    return (cq.Workplane("XY")
            .box(240.0, 120.0, 4.0 * H_CUP, centered=(True, False, False))
            .translate((0.0, y0, -H_CUP)))

# ---------- cup body: cylinder with flat back ----------
outer = (cq.Workplane("XY").circle(R_OUT).extrude(H_CUP)
         .intersect(cutter_box(BACK_Y)))
inner = (cq.Workplane("XY").circle(R_OUT - WALL).extrude(H_CUP + 6.0)
         .translate((0.0, 0.0, T_BOT))
         .intersect(cutter_box(BACK_Y + WALL)))

cup = outer.cut(inner)
cup = cup.edges(">Z").fillet(1.2)          # soften the rim

# ---------- mounting plate ----------
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_TOP, centered=(True, True, False))
         .translate((0.0, BACK_Y - PLATE_T / 2.0, 0.0)))

result = cup.union(plate)
result = result.edges("|Y and >Z").fillet(5.0)   # rounded top corners of plate

# ---------- screw holes (countersunk) + drain hole ----------
cutters = []
for sx in (-SCREW_X, SCREW_X):
    cutters.append(cq.Solid.makeCylinder(
        2.4, PLATE_T + 2.0,
        cq.Vector(sx, BACK_Y + 1.0, SCREW_Z), cq.Vector(0.0, -1.0, 0.0)))
    cutters.append(cq.Solid.makeCone(
        4.6, 2.4, 2.2,
        cq.Vector(sx, BACK_Y, SCREW_Z), cq.Vector(0.0, -1.0, 0.0)))

cutters.append(cq.Solid.makeCylinder(
    2.5, T_BOT + 2.0,
    cq.Vector(0.0, 10.0, -1.0), cq.Vector(0.0, 0.0, 1.0)))

for c in cutters:
    result = result.cut(cq.Workplane("XY").newObject([c]))