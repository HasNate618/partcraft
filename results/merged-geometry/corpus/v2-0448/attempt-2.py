import cadquery as cq
import math

W = 320.0      # width (X)
D = 240.0      # depth (Y)
H_F = 12.0     # deck height at front
H_B = 110.0    # deck height at back
WALL = 5.0     # wall thickness
LIP_H = 60.0   # front lip height
LIP_T = 8.0    # front lip thickness
R = 4.0        # fillet radius

# ---------------- outer solid: wedge + front lip ----------------
wedge = (cq.Workplane("YZ")
         .polyline([(0, 0), (D, 0), (D, H_B), (0, H_F)])
         .close()
         .extrude(W))

lip = cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=(False, False, False))

outer = wedge.union(lip)
outer = outer.edges().fillet(R)

# ---------------- inner cavity (5 mm walls, open bottom) ----------------
ang = math.atan2(H_B - H_F, D)
dy = WALL * math.sin(ang)
dz = WALL * math.cos(ang)
y0 = dy
z0 = H_F - dz
slope = (H_B - H_F) / D

def z_in(y):
    return z0 + slope * (y - y0)

yf = LIP_T
yb = D - WALL

inner = (cq.Workplane("YZ")
         .polyline([(yf, -1.0), (yb, -1.0), (yb, z_in(yb)), (yf, z_in(yf))])
         .close()
         .extrude(W - 2 * WALL)
         .translate((WALL, 0, 0)))

result = outer.cut(inner)

# ---------------- five 30 x 8 ventilation slots in the deck ----------------
def slot(cx, cy):
    zc, h = 40.0, 80.0
    s = cq.Workplane("XY", origin=(cx, cy, zc)).rect(22, 8).extrude(h)
    s = s.union(cq.Workplane("XY", origin=(cx + 11, cy, zc)).circle(4).extrude(h))
    s = s.union(cq.Workplane("XY", origin=(cx - 11, cy, zc)).circle(4).extrude(h))
    return s

cutter = None
for cx in (32.0, 96.0, 160.0, 224.0, 288.0):
    s = slot(cx, 150.0)
    cutter = s if cutter is None else cutter.union(s)

result = result.cut(cutter)