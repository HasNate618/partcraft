import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
W         = 85.0   # overall width  (X)
D         = 65.0   # overall depth  (Y)
H         = 95.0   # overall height (Z)
PLATE_T   = 5.0    # back-plate thickness
PLATE_A   = 70.0   # single back plate, 70 deg from horizontal
BASE_T    = 5.0    # base plate thickness
FOOT_D    = 25.0   # base foot depth (lip front face -> plate front face at bed)
LIP_H     = 12.0   # lip height above base top face
LIP_T     = 5.0    # lip thickness
GUS_T     = 4.0    # side gusset thickness
GUS_TOP   = 45.0   # height at which gussets meet the plate
GUS_FRONT = 14.0   # front edge of gussets on the base shelf
OVL       = 1.0    # overlap used for robust boolean unions

a  = math.radians(90.0 - PLATE_A)   # lean-back angle (20 deg from vertical)
m  = math.tan(a)                    # horizontal run per unit rise
ht = PLATE_T / math.cos(a)          # horizontal thickness of the leaning plate

# plate front face meets the bed at y0 so the overall depth is exactly D
y0 = D - H * m - ht                 # ~25.1

# ---- base foot: 5 mm thick, 25 mm deep, rear face flush with plate front face
base = (cq.Workplane("YZ")
        .polyline([(0.0, 0.0),
                   (y0 + OVL, 0.0),
                   (y0 + OVL + m * BASE_T, BASE_T),
                   (0.0, BASE_T)])
        .close().extrude(W / 2.0, both=True))

# ---- single 70 deg back plate, 5 mm thick, top cut flat at z = H
plate = (cq.Workplane("YZ")
         .polyline([(y0, 0.0),
                    (y0 + ht, 0.0),
                    (y0 + ht + H * m, H),
                    (y0 + H * m, H)])
         .close().extrude(W / 2.0, both=True))

# ---- front lip: 5 mm thick, 12 mm above the base shelf
lip = (cq.Workplane("YZ")
       .polyline([(0.0, 0.0), (LIP_T, 0.0),
                  (LIP_T, BASE_T + LIP_H), (0.0, BASE_T + LIP_H)])
       .close().extrude(W / 2.0, both=True))

# ---- triangular side gusset, 4 mm thick, rear edge buried 0.8 mm in the plate
g_zb = BASE_T - OVL
g_rear_b = y0 + m * g_zb + 0.8
g_rear_t = y0 + m * GUS_TOP + 0.8
gusset = (cq.Workplane("YZ")
          .polyline([(GUS_FRONT, g_zb), (g_rear_b, g_zb), (g_rear_t, GUS_TOP)])
          .close().extrude(GUS_T))
gus_r = gusset.translate((W / 2.0 - GUS_T, 0.0, 0.0))
gus_l = gusset.translate((-W / 2.0, 0.0, 0.0))

result = (base.union(plate).union(lip).union(gus_r).union(gus_l).clean())

# sanity checks
bb = result.val().BoundingBox()
print("bbox  X: %.2f  Y: %.2f  Z: %.2f" % (bb.xlen, bb.ylen, bb.zlen))
print("solids: %d" % len(result.solids().vals()))