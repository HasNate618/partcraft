import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
PITCH  = 1.814          # 14 TPI  -> 7/8"-14 UNF style neck
R_BORE = 10.25          # cap minor radius (bore)  ~20.5 dia
R_ROOT = 11.30          # thread groove bottom radius ~22.6 dia
Z_T0   = 0.40           # thread start measured from mouth
Z_T1   = 13.00          # thread end
CAV_D  = 14.20          # cavity depth = gasket seat height
R_OUT  = 13.30          # skirt outer radius
H      = 18.00          # overall height

# ---------------- body ----------------
body = cq.Workplane("XY").circle(R_OUT).extrude(H)
body = body.faces(">Z").edges().fillet(1.6)      # rounded top rim
body = body.faces("<Z").edges().chamfer(0.8)     # bottom outer chamfer

# cavity with 45 deg lead-in chamfer at the mouth
bore = cq.Solid.makeCylinder(
    R_BORE, CAV_D - 1.0, cq.Vector(0, 0, 1.0), cq.Vector(0, 0, 1)
)
lead_in = cq.Solid.makeCone(
    R_BORE + 1.0, R_BORE, 2.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1)
)
cav = bore.fuse(lead_in)
body = body.cut(cav)

# ---------------- internal thread ----------------
r_mid = 0.5 * (10.15 + R_ROOT)
helix = cq.Wire.makeHelix(
    pitch=PITCH, height=Z_T1 - Z_T0, radius=r_mid, center=(0, 0, Z_T0)
)
# trapezoidal groove, 30 deg flanks, wider at the bore
pts = [(10.15, -0.808), (R_ROOT, -0.15), (R_ROOT, 0.15), (10.15, 0.808)]
thread = (
    cq.Workplane("XZ", origin=(0, 0, Z_T0))
    .polyline(pts)
    .close()
    .sweep(cq.Workplane(obj=helix), isFrenet=True)
)
body = body.cut(thread)

# ---------------- finger grip flutes ----------------
cutters = []
for i in range(10):
    ang = math.radians(i * 36.0)
    cutters.append(
        cq.Solid.makeCylinder(
            2.2,
            17.3,
            cq.Vector(14.65 * math.cos(ang), 14.65 * math.sin(ang), -1.5),
            cq.Vector(0, 0, 1),
        )
    )
body = body.cut(cq.Compound.makeCompound(cutters))

# --- sanity check: the swept thread really is a full helix ---
tv = thread.val().Volume()
tb = thread.val().BoundingBox()
assert 380.0 < tv < 750.0, ("thread volume", tv)
assert abs(tb.xmax - 11.35) < 0.4 and abs(tb.xmin + 11.35) < 0.4, (tb.xmin, tb.xmax)
assert 13.0 < tb.zlen < 15.0, tb.zlen

result = body