import cadquery as cq
import math

# ---------------- design parameters (mm) ----------------
RUN      = 235.0     # horizontal length of the ramp
RISE     = 195.0     # height reached at the top (couch / bed side)
WIDTH    = 195.0     # overall width
RAIL_W   = 13.0      # width of each side rail
DROP     = 7.0       # recess of the walking channel below the rail tops
RIB_H    = 4.0       # anti-slip ridge height
RIB_W    = 6.0       # anti-slip ridge width along the slope
RIB_STEP = 40.0      # ridge pitch
FRONT_H  = 16.0      # thickness of the ramp at the floor end

CH_W = WIDTH - 2.0 * RAIL_W
L = math.hypot(RUN, RISE - FRONT_H)
DX, DZ = RUN / L, (RISE - FRONT_H) / L
NX, NZ = -DZ, DX          # unit normal of the walking surface


def surf(t, off=0.0):
    """point on the walking surface: t along the slope, off along the normal"""
    return (t * DX + off * NX, FRONT_H + t * DZ + off * NZ)


def prism(pts, w):
    s = cq.Workplane("XZ").polyline(pts).close().extrude(w)
    bb = s.val().BoundingBox()
    return s.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))


def disc(x, z, r, w):
    s = cq.Workplane("XZ").moveTo(x, z).circle(r).extrude(w)
    bb = s.val().BoundingBox()
    return s.translate((0.0, -(bb.ymin + bb.ymax) / 2.0, 0.0))


# ---------------- main wedge body ----------------
body = prism([(0, 0), (RUN, 0), (RUN, RISE), (0, FRONT_H)], WIDTH)

# ---------------- recessed walking channel between the side rails ----------
f0 = surf(-60.0, -DROP)
f1 = surf(L + 60.0, -DROP)
H = 260.0
cut_poly = [f0, f1,
            (f1[0] + H * NX, f1[1] + H * NZ),
            (f0[0] + H * NX, f0[1] + H * NZ)]
body = body.cut(prism(cut_poly, CH_W))

# ---------------- transverse anti-slip grip ridges ------------------------
t = RIB_STEP
while t + RIB_W < L - 40.0:
    a = surf(t, -DROP)
    b = surf(t + RIB_W, -DROP)
    c = (b[0] + RIB_H * NX, b[1] + RIB_H * NZ)
    d = (a[0] + RIB_H * NX, a[1] + RIB_H * NZ)
    body = body.union(prism([a, b, c, d], CH_W))
    t += RIB_STEP

# ---------------- lightening holes through the web ------------------------
body = body.cut(disc(95.0, 42.0, 16.0, WIDTH + 20.0))
body = body.cut(disc(175.0, 80.0, 16.0, WIDTH + 20.0))

# ---------------- soft edges ---------------------------------------------
try:
    body = body.faces(">X").edges("|Y").fillet(3.0)
except Exception:
    pass
try:
    body = body.faces("<X").edges("|Y").fillet(2.0)
except Exception:
    pass

result = body.clean()