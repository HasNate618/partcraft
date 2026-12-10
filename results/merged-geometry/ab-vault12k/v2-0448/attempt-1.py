import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 320.0      # overall width  (X)
D        = 240.0      # overall depth  (Y)
H_FRONT  = 12.0       # top surface height at the front
H_BACK   = 110.0      # top surface height at the back
WALL     = 5.0        # wall thickness (top plate, back, sides)
LIP_H    = 60.0       # front lip height
LIP_T    = 8.0        # front lip thickness
R        = 4.0        # fillet radius
N_SLOT   = 5
SLOT_W   = 30.0
SLOT_D   = 8.0
SLOT_Y   = 124.0      # slot centre in Y

SLOPE = (H_BACK - H_FRONT) / D
THETA = math.atan(SLOPE)

def ztop(y):
    return H_FRONT + SLOPE * y

# inner top surface = outer slope offset 5 mm perpendicular inwards
def zinner(y):
    return ztop(y) - WALL * (SLOPE * math.sin(THETA) + math.cos(THETA))

# ---------------- outer wedge solid ----------------
pts = [(0.0, 0.0), (D, 0.0), (D, H_BACK), (LIP_T, ztop(LIP_T)), (LIP_T, LIP_H)]
outer = (cq.Workplane("YZ", origin=(-W/2.0, 0, 0))
         .moveTo(*pts[0])
         .lineTo(*pts[1])
         .lineTo(*pts[2])
         .lineTo(*pts[3])
         .lineTo(*pts[4])
         .threePointArc((LIP_T/2.0, LIP_H + R), (0.0, LIP_H))
         .close()
         .extrude(W))

level = 0
try:
    # every edge except the two tangent lines where the lip round meets the flats
    keep = [e for e in outer.edges().vals() if abs(e.Center().z - LIP_H) > 1e-6]
    outer = outer.newObject(keep).fillet(R)
    level = 1
except Exception as ex:
    print("fillet L1 failed:", ex)
    try:
        long_edges = [e for e in outer.edges("|X").vals()]
        outer = outer.newObject(long_edges).fillet(R)
        level = 2
    except Exception as ex2:
        print("fillet L2 failed:", ex2)

print("fillet level:", level, "edges:", len(outer.edges().vals()))

# ---------------- hollow the underside (5 mm walls) ----------------
cav = [(LIP_T, -1.0), (D - WALL, -1.0), (D - WALL, zinner(D - WALL)), (LIP_T, zinner(LIP_T))]
cutter = (cq.Workplane("YZ", origin=(-W/2.0 + WALL, 0, 0))
          .moveTo(*cav[0])
          .lineTo(*cav[1])
          .lineTo(*cav[2])
          .lineTo(*cav[3])
          .close()
          .extrude(W - 2.0 * WALL))
part = outer.cut(cutter)

# ---------------- five ventilation slots in the top ----------------
pitch = W / N_SLOT
xs = [-pitch * 2.0, -pitch, 0.0, pitch, pitch * 2.0]
zc = 0.5 * (ztop(SLOT_Y) + zinner(SLOT_Y))
tool = None
for xi in xs:
    b = (cq.Workplane("XY")
         .box(SLOT_W, SLOT_D, 40.0)
         .rotate((0, 0, 0), (1, 0, 0), math.degrees(THETA))
         .translate((xi, SLOT_Y, zc)))
    tool = b if tool is None else tool.union(b)
part = part.cut(tool)

result = part.clean()

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("volume", result.val().Volume())
print("solids", len(result.solids().vals()))