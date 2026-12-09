import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 60.0        # bracket width, along Y
H = 70.0        # wall flange height, along Z
D = 60.0        # shelf flange depth, along X
T = 6.0         # flange thickness
RIB_T = 10.0    # diagonal brace thickness, along Y
RIB_LEG = 45.0  # brace leg length measured along each flange
HOLE_D = 4.5    # screw clearance diameter
CSK_D = 9.0     # countersink diameter
CSK_A = 82.0    # countersink included angle (deg)

# ---------------- flanges ----------------
shelf = cq.Workplane("XY").box(D, W, T, centered=(False, False, False))
wall = cq.Workplane("XY").box(T, W, H, centered=(False, False, False))

# ---------------- diagonal brace (45 deg hypotenuse, self supporting) -------
brace = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (RIB_LEG, 0.0), (0.0, RIB_LEG)])
    .close()
    .extrude(RIB_T)                 # extrudes toward -Y
)
brace = brace.translate((0.0, W / 2 + RIB_T / 2, 0.0))

bracket = shelf.union(wall).union(brace)

# ---------------- countersunk screw holes ----------------
EXT = 1.0                                     # start cutters outside the part
half = math.radians(CSK_A / 2)
r0 = CSK_D / 2 + EXT * math.tan(half)         # cone radius 1 mm off the face
cone_h = r0 / math.tan(half)

cutters = []
# wall flange: countersink on the outer face (x = 0), screw axis +X
for y in (15.0, 45.0):
    z = 52.0
    p = cq.Vector(-EXT, y, z)
    cutters.append(cq.Solid.makeCone(r0, 0.0, cone_h, p, cq.Vector(1, 0, 0)))
    cutters.append(cq.Solid.makeCylinder(HOLE_D / 2, T + 2 * EXT + 1.0, p, cq.Vector(1, 0, 0)))

# shelf flange: countersink on the underside (z = 0), screw axis +Z
for y in (15.0, 45.0):
    x = 45.0
    p = cq.Vector(x, y, -EXT)
    cutters.append(cq.Solid.makeCone(r0, 0.0, cone_h, p, cq.Vector(0, 0, 1)))
    cutters.append(cq.Solid.makeCylinder(HOLE_D / 2, T + 2 * EXT + 1.0, p, cq.Vector(0, 0, 1)))

for c in cutters:
    bracket = bracket.cut(cq.Workplane(obj=c))

# ---------------- fillet the brace-to-flange joints (stress riser) ----------
yl = W / 2 - RIB_T / 2
yr = W / 2 + RIB_T / 2


def brace_joint(edge):
    c = edge.Center()
    if not (abs(c.y - yl) < 0.05 or abs(c.y - yr) < 0.05):
        return False
    if abs(c.x - T) < 0.05 and (T + 1.0) < c.z < (RIB_LEG - 1.0):
        return True   # joint running up the wall flange
    if abs(c.z - T) < 0.05 and (T + 1.0) < c.x < (RIB_LEG - 1.0):
        return True   # joint running along the shelf flange
    return False


joints = bracket.edges().filter(brace_joint)
bracket = joints.fillet(2.0)

# ---------------- round the vertical corner edges ----------------
bracket = bracket.edges("|Z").fillet(2.5)

result = bracket