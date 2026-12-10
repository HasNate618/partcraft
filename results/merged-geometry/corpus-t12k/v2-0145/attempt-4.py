import cadquery as cq
from cadquery import Vector, Compound

# ---------- parameters (mm) ----------
T      = 6.0     # plate thickness
HX     = 165.0   # half width  -> 330 assembled
HY     = 106.0   # half depth  -> 212 assembled
LIP_W  = 6.0     # rim width
LIP_H  = 6.0     # rim height above plate
RIB_H  = 2.5     # underside grip rib height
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

# ---------- one generic half, joint plane at x = 0 ----------
body = bx(0, HX, -HY, HY, 0, T + LIP_H).cut(
       bx(0, HX - LIP_W, -HY + LIP_W, HY - LIP_W, T, T + LIP_H))

add = []
xs = [12.0 + i * PITCH for i in range(13)]     # rib lines, x = 12..156
ys = [i * PITCH for i in range(-8, 9)]         # rib lines, y = -96..96
for x in xs:                                   # ribs running front-back
    add.append(bx(x - RIB_W / 2, x + RIB_W / 2, -HY + 4, HY - 4, -RIB_H, 0.2))
for y in ys:                                   # ribs running left-right
    add.append(bx(4, HX - 4, y - RIB_W / 2, y + RIB_W / 2, -RIB_H, 0.2))

# dovetail tenon, protrudes into the neighbour at -x, on the +y side
pts_ten = [(1.0, DOV_A + FLARE * 1.0 / DOV_L),
           (1.0, DOV_B - FLARE * 1.0 / DOV_L),
           (-DOV_L, DOV_B + FLARE),
           (-DOV_L, DOV_A - FLARE)]
add.append(pr(pts_ten, 0, T))
body = body.fuse(Compound.makeCompound(add))

# dovetail socket, recessed at +x, on the -y side
def s_lo(x): return -DOV_B - CLR - FLARE * x / DOV_L
def s_hi(x): return -DOV_A + CLR + FLARE * x / DOV_L
pts_soc = [(-0.6, s_lo(-0.6)), (ZFAR, s_lo(ZFAR)),
           (ZFAR, s_hi(ZFAR)), (-0.6, s_hi(-0.6))]
body = body.cut(pr(pts_soc, 0, T))

# ---------- second, identical half: rotate 180 deg about Z and butt-join ----------
other = body.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 180)
other = other.translate(Vector(0.05, 0, 0))
solid = body.fuse(other)

result = cq.Workplane("XY").newObject([solid])