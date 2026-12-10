import cadquery as cq
import math

# ---------------- parameters ----------------
L      = 260.0          # length  (X)
W      = 100.0          # width   (Y)
H      = 60.0           # height  (Z, at the back)
TILT   = 10.0           # back rake of the display face (deg)
R      = 21.0           # cradle radius (42 mm dia)
DEPTH  = 25.0           # cradle depth
CR     = 4.0            # cradle bottom corner radius
ROW_Y  = 23.0           # +/- row centres
NX     = 6              # cradles per row
BASE   = 3.0            # minimum base / wall (material)

t = math.tan(math.radians(TILT))

# uniform wall between the six cradles and the two end walls:
# 5*p + 42 + 2*(p-42) = 260  ->  p = 302/7
PITCH = 302.0 / 7.0
X0    = (PITCH - 2.0 * R) + R      # first cradle centre (end wall = PITCH-42)

def zface(y):
    """height of the raked display face at y"""
    return H - (W / 2.0 - y) * t

# ---------------- body: raked-top prism ----------------
prof = [(-W / 2.0, 0.0), (W / 2.0, 0.0), (W / 2.0, H), (-W / 2.0, H - W * t)]
body = cq.Workplane("YZ").polyline(prof).close().extrude(L)   # x: 0..L
# round the four upright corners
body = body.edges("|Z").fillet(6.0)

# ---------------- cradle cutter (revolved cup, local +Z = axis) ----------------
mid_ang = math.radians(45.0)
arc_mid = (R - CR + CR * math.cos(mid_ang), -(DEPTH - CR) - CR * math.sin(mid_ang))

cup = (cq.Workplane("XZ")
       .moveTo(0.0, 12.0)                       # 12 mm above the rim (clean cut)
       .lineTo(R, 12.0)
       .lineTo(R, -(DEPTH - CR))
       .threePointArc(arc_mid, (R - CR, -DEPTH))
       .lineTo(0.0, -DEPTH)
       .close()
       .revolve(360, (0, 0, 0), (0, 0, 1)))

rack = body
for yc in (-ROW_Y, ROW_Y):
    for i in range(NX):
        xc = X0 + i * PITCH
        cut = cup.rotate((0, 0, 0), (1, 0, 0), TILT)
        cut = cut.translate((xc, yc, zface(yc)))
        rack = rack.cut(cut)

result = rack.translate((-L / 2.0, 0, 0))