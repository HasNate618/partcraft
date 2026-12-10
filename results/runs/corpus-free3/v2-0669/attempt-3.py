import cadquery as cq
import math

# ---------------- parameters ----------------
L      = 260.0          # length  (X)
W      = 100.0          # width   (Y)
H      = 60.0           # height  (Z, at the back)
TILT   = 10.0           # back rake of the display face (deg)
R      = 21.0           # cradle radius (42 mm dia)
DEPTH  = 25.0           # cradle depth (along cradle axis)
CR     = 4.0            # cradle bottom corner radius
ROW_Y  = 23.0           # +/- row centres
NX     = 6              # cradles per row

t = math.tan(math.radians(TILT))

# uniform 1.143 mm walls: 5*p + 42 + 2*(p-42) = 260  ->  p = 302/7
PITCH = (L + 2.0 * R) / 7.0        # 43.143
X0    = (PITCH - 2.0 * R) + R      # first cradle centre

def zface(y):
    """height of the raked display face at y"""
    return H - (W / 2.0 - y) * t

# ---------------- body: raked-top prism, 260 x 100 x 60 ----------------
prof = [(-W / 2.0, 0.0), (W / 2.0, 0.0), (W / 2.0, H), (-W / 2.0, H - W * t)]
body = cq.Workplane("YZ").polyline(prof).close().extrude(L)   # x: 0..L
body = body.edges("|Z").fillet(6.0)                           # upright corner rounds

# ---------------- cradle cutter: cup, axis = local +Z ----------------
cup = (cq.Workplane("XY")
       .workplane(offset=-DEPTH)
       .circle(R)
       .extrude(DEPTH + 12.0))                  # 12 mm proud of the face
cup = cup.edges("<Z").fillet(CR)                # rounded seat bottom

# cut 2 rows x 6 cradles, normal to the raked face
rack = body
for yc in (-ROW_Y, ROW_Y):
    for i in range(NX):
        xc = X0 + i * PITCH
        cut = cup.rotate((0, 0, 0), (1, 0, 0), TILT)
        cut = cut.translate((xc, yc, zface(yc)))
        rack = rack.cut(cut)

result = rack.translate((-L / 2.0, 0, 0))

# ---- reporting ----
bb = result.val().BoundingBox()
print("bbox  %.2f x %.2f x %.2f" % (bb.xlen, bb.ylen, bb.zlen))
print("volume %.0f mm3" % result.val().Volume())
print("min Z of cradle floors:")
for yc in (-ROW_Y, ROW_Y):
    print("   row y=%.1f  face z=%.2f  floor z=%.2f" %
          (yc, zface(yc), zface(yc) - DEPTH * math.cos(math.radians(TILT))))
print("wall between cradles in a row: %.3f mm" % (PITCH - 2 * R))
print("end wall: %.3f mm" % (PITCH - 2 * R))
print("front/back land: %.2f / %.2f mm" %
      (50 - ROW_Y - R * math.cos(math.radians(TILT)),
       50 - ROW_Y - R * math.cos(math.radians(TILT))))