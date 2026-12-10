import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
OD       = 52.0
H        = 18.0
TOP_T    = 4.0
WALL     = 3.0
BORE     = OD - 2*WALL          # 46
CAV_D    = H - TOP_T            # 14
GRV_D    = BORE + 4.0           # 50  (2 mm deep groove)
GRV_Z0, GRV_Z1 = 6.0, 10.0

BAND_Z0, BAND_Z1 = 4.0, 14.0
BAND_H  = BAND_Z1 - BAND_Z0

R_OUT    = OD/2.0               # 26
DEPTH    = 0.8                  # knurl diamond depth
R_VAL    = R_OUT - DEPTH        # 25.2
R_MID    = (R_OUT + R_VAL)/2.0
KN_A     = (R_OUT - R_VAL)/2.0
NLOBE    = 24                   # diamonds columns = 2*NLOBE
TWIST    = 1.0/R_OUT            # 45 deg helix ridges
STEPS    = NLOBE*4              # angular samples (kinks land on samples)

# ---------------- diamond knurl band ----------------
def r_knurl(theta, zrel):
    u = NLOBE*theta
    p = NLOBE*TWIST*zrel
    return R_MID + KN_A*min(math.cos(u-p), math.cos(u+p))

NZ = 21
wires = []
for i in range(NZ):
    z = BAND_Z0 + BAND_H*i/(NZ-1.0)
    zr = z - BAND_Z0
    pts = []
    for j in range(STEPS):
        th = 2.0*math.pi*j/STEPS
        r = r_knurl(th, zr)
        pts.append((r*math.cos(th), r*math.sin(th)))
    w = cq.Workplane("XY", origin=(0, 0, z)).polyline(pts).close().wire().val()
    wires.append(w)

band = cq.Workplane(obj=cq.Solid.makeLoft(wires, ruled=True))

# ---------------- outer body ----------------
outer = cq.Workplane("XY").circle(R_OUT).extrude(H)
recess = (cq.Workplane("XY").workplane(offset=BAND_Z0)
          .circle(R_OUT - 0.9).extrude(BAND_H))
outer = outer.cut(recess).union(band)

# ---------------- cavity + snap groove ----------------
cav = cq.Workplane("XY").circle(BORE/2.0).extrude(CAV_D)
grv = (cq.Workplane("XY").workplane(offset=GRV_Z0)
       .circle(GRV_D/2.0).extrude(GRV_Z1-GRV_Z0))
part = outer.cut(cav).cut(grv)

# ---------------- pipe lead-in chamfer at the open end ----------------
lead = cq.Workplane(obj=cq.Solid.makeCone(24.0, BORE/2.0, 1.2,
                                          cq.Vector(0, 0, -0.2),
                                          cq.Vector(0, 0, 1)))
part = part.cut(lead)

# ---------------- top outer edge chamfer ----------------
part = part.faces(">Z").edges().chamfer(1.0)

result = part.solids().clean()