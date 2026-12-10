import cadquery as cq
from cadquery import Vector, Compound

# ---------- parameters (mm) ----------
T      = 6.0
HX     = 165.0
HY     = 106.0
LIP_W  = 6.0
LIP_H  = 6.0
RIB_H  = 2.5
RIB_W  = 3.0
PITCH  = 12.0
DOV_L  = 9.5
DOV_A  = 3.0
DOV_B  = 13.0
FLARE  = 4.0
CLR    = 0.3
ZFAR   = DOV_L + 0.4

def bx(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)).val())

def pr(pts, z0, z1):
    return (cq.Workplane("XY").polyline(pts).close()
            .extrude(z1 - z0).translate((0, 0, z0)).val())

body = bx(0, HX, -HY, HY, 0, T + LIP_H).cut(
       bx(0, HX - LIP_W, -HY + LIP_W, HY - LIP_W, T, T + LIP_H))

add = []
xs = [12.0 + i * PITCH for i in range(13)]
ys = [i * PITCH for i in range(-8, 9)]
for x in xs:
    add.append(bx(x - RIB_W / 2, x + RIB_W / 2, -HY + 4, HY - 4, -RIB_H, 0))
for y in ys:
    add.append(bx(4, HX - 4, y - RIB_W / 2, y + RIB_W / 2, -RIB_H, 0))

pts_ten = [(1.0, DOV_A + FLARE * 1.0 / DOV_L),
           (1.0, DOV_B - FLARE * 1.0 / DOV_L),
           (-DOV_L, DOV_B + FLARE),
           (-DOV_L, DOV_A - FLARE)]
add.append(pr(pts_ten, 0, T))
body = body.fuse(Compound.makeCompound(add))

def s_lo(x): return -DOV_B - CLR - FLARE * x / DOV_L
def s_hi(x): return -DOV_A + CLR + FLARE * x / DOV_L
pts_soc = [(-0.6, s_lo(-0.6)), (ZFAR, s_lo(ZFAR)),
           (ZFAR, s_hi(ZFAR)), (-0.6, s_hi(-0.6))]
body = body.cut(pr(pts_soc, 0, T))

result = cq.Workplane("XY").newObject([body])