import cadquery as cq
import math

W, D, H, T, L = 280.0, 200.0, 60.0, 5.0, 300.0
ANG = math.radians(75.0)
LEDGE_D = 10.0
ux, uz = math.cos(ANG), math.sin(ANG)
nx, nz = math.sin(ANG), -math.cos(ANG)
A = (D / 2.0, H)

def y_front(z):
    return A[0] + ux * (z - A[1]) / uz

def y_back(z, inset=0.0):
    return y_front(z) + nx * T - inset

def prism(pts):
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(W).translate((-W / 2.0, 0, 0)))

base = prism([(-D / 2.0, 0.0), (D / 2.0, 0.0), (D / 2.0, H)])

emb = 32.0
p1 = (A[0] - ux * emb, A[1] - uz * emb)
p2 = (A[0] + ux * L, A[1] + uz * L)
plate = prism([p1, p2, (p2[0] + nx * T, p2[1] + nz * T), (p1[0] + nx * T, p1[1] + nz * T)])

z_top, z_bot = 70.0, 45.0
y_lip = y_front(z_top) - LEDGE_D
ledge = prism([(y_lip, z_bot), (y_back(z_bot, 0.4), z_bot),
               (y_back(z_top, 0.4), z_top), (y_lip, z_top)])

result = base.union(plate).union(ledge)

# --- verification slices -------------------------------------------------
def rect_of(sec):
    bb = sec.val().BoundingBox()
    return "y[%.1f..%.1f] x[%.1f..%.1f] area=%.0f" % (
        bb.ymin, bb.ymax, bb.xmin, bb.xmax, sec.val().Area())

for z in (5, 30, 58, 65, 69, 200, 349):
    s = result.faces(">Z").workplane(origin=(0, 0, z)).section()
    print("z=%5.1f  %s" % (z, rect_of(s) if s.vals() else "empty"))

bb = result.val().BoundingBox()
print("solids=%d  bbox=%.1f x %.1f x %.1f  vol=%.0f" %
      (len(result.solids().vals()), bb.xlen, bb.ylen, bb.zlen, result.val().Volume()))