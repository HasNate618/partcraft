import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
R_RIM, H_RIM = 46.0, 92.0     # outer radius / height at rim
R_BOT, CHAM  = 18.0, 8.0      # flat bottom radius, 45deg chamfer height
C_AXIS       = 18.0           # distance from wall plane (y=0) to pot axis
WALL         = 4.5            # wall / back thickness
FLOOR        = 4.0            # floor thickness

# ---------------- outer silhouette profile ----------------
spline_pts = [(26.0, 8.0), (34.0, 20.0), (41.0, 45.0), (45.0, 75.0), (46.0, 92.0)]

# sample the wall spline and offset it inward to build the cavity wall
sp = cq.Edge.makeSpline([cq.Vector(p[0], 0.0, p[1]) for p in spline_pts])
N = 40
inner_pts = []
for i in range(N + 1):
    t = i / N
    p = sp.positionAt(t)
    tg = sp.tangentAt(t)
    n_out = cq.Vector(tg.z, 0.0, -tg.x)          # outward normal (XZ plane)
    q = p + n_out.multiply(-WALL)
    inner_pts.append((q.x, q.z))

# cavity: floor at z=FLOOR, 45 deg offset of the chamfer, then the offset spline
r_floor = (R_BOT - WALL / math.sqrt(2)) + (FLOOR - WALL / math.sqrt(2))

outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BOT, 0)
    .lineTo(R_BOT + CHAM, CHAM)
    .spline(spline_pts[1:], includeCurrent=True)
    .lineTo(0, H_RIM)
    .close()
    .revolve(360, (0, 0), (0, 1))
    .translate((0, C_AXIS, 0))
)

cavity = (
    cq.Workplane("XZ")
    .moveTo(0, FLOOR)
    .lineTo(r_floor, FLOOR)
    .lineTo(*inner_pts[0])
    .spline(inner_pts[1:], includeCurrent=True)
    .lineTo(0, H_RIM + 3)
    .close()
    .revolve(360, (0, 0), (0, 1))
    .translate((0, C_AXIS, 0))
)

# clip: outer flush with wall plane y=0, cavity keeps a WALL-thick back
body = outer.cut(cq.Workplane("XY").box(400, 400, 400).translate((0, -200, 0)))
cavity = cavity.cut(cq.Workplane("XY").box(400, 400, 400).translate((0, -200 + WALL, 0)))
body = body.cut(cavity)

# ---------------- soften the rim ----------------
try:
    body = body.faces(">Z").edges("%CIRCLE").fillet(1.5)
except Exception as e:
    print("rim fillet skipped:", e)

# ---------------- hanger tab above the rim ----------------
TAB_TOP, TAB_HW, TAB_R = 118.0, 17.0, 8.0
tab = (
    cq.Workplane("XZ")
    .moveTo(-TAB_HW, 86)
    .lineTo(-TAB_HW, TAB_TOP - TAB_R)
    .threePointArc((-TAB_HW + TAB_R * 0.7071, TAB_TOP - TAB_R * 0.2929),
                   (-TAB_HW + TAB_R, TAB_TOP))
    .lineTo(TAB_HW - TAB_R, TAB_TOP)
    .threePointArc((TAB_HW - TAB_R * 0.7071, TAB_TOP - TAB_R * 0.2929),
                   (TAB_HW, TAB_TOP - TAB_R))
    .lineTo(TAB_HW, 86)
    .close()
    .extrude(-WALL)                 # y = 0 .. WALL, flush with the wall plane
)
body = body.union(tab)

# ---------------- keyhole: round hole low, narrow slot rising ----------------
KH_Z, KH_R, SLOT_HW = 98.0, 4.5, 2.3
kh = (
    cq.Workplane("XZ")
    .moveTo(0, KH_Z)
    .circle(KH_R)
    .moveTo(-SLOT_HW, KH_Z)
    .lineTo(-SLOT_HW, 110)
    .threePointArc((0, 110 + SLOT_HW), (SLOT_HW, 110))
    .lineTo(SLOT_HW, KH_Z)
    .close()
    .extrude(-(WALL + 2))
)
body = body.cut(kh)

# ---------------- drainage holes in the floor ----------------
drain = (
    cq.Workplane("XY")
    .pushPoints([(0, C_AXIS - 8), (-7, C_AXIS - 4), (7, C_AXIS - 4)])
    .circle(2.0)
    .extrude(12)
)
result = body.cut(drain)