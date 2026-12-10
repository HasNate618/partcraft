import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L, W = 120.0, 80.0      # footprint
WALL = 3.0
TRAY_H = 8.0            # drip tray height
FLOOR = 2.5             # tray floor thickness
R_OUT = 8.0             # outer corner radius
R_IN = R_OUT - WALL     # cavity corner radius

Z0 = 22.0               # deck plane height at x = 0
SLOPE = 1.0/20.0        # deck fall toward +X (2.86 deg)

def ztop(x):
    return Z0 - x*SLOPE

def rounded_prism(w, d, h, r, z=0.0):
    s = (cq.Workplane("XY").box(w, d, h, centered=(True, True, False))
         .translate((0, 0, z)))
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s

outer_env = rounded_prism(L, W, 60.0, R_OUT, 0.0)

# ---------------- drip tray ----------------
tray = rounded_prism(L, W, TRAY_H, R_OUT)
cav = rounded_prism(L - 2*WALL, W - 2*WALL, TRAY_H - FLOOR + 6.0, R_IN, FLOOR)
tray = tray.cut(cav)

# ---------------- half space cutter: everything above deck plane ----------------
ang = math.degrees(math.atan(SLOPE))
cutter = (cq.Workplane("XY").box(900, 900, 300, centered=(True, True, False))
          .rotate((0, 0, 0), (0, 1, 0), ang)
          .translate((0, 0, Z0)))

# ---------------- side wall ring, sloped top ----------------
ring = rounded_prism(L, W, 40.0, R_OUT, TRAY_H).cut(
        rounded_prism(L - 2*WALL, W - 2*WALL, 40.0, R_IN, TRAY_H))
ring = ring.cut(cutter)

# ---------------- grate ribs (12 ribs, 4 wide, 6 gap) ----------------
ribs = None
for i in range(12):
    x0 = -57.0 + 10.0*i
    zb = ztop(x0 + 4.0) - 3.5          # flat horizontal underside (bridgeable)
    h = ztop(x0) - zb
    b = (cq.Workplane("XY").box(4.0, W, h, centered=(True, True, False))
         .translate((x0 + 2.0, 0, zb)))
    ribs = b if ribs is None else ribs.union(b)
ribs = ribs.cut(cutter)

body = tray.union(ring).union(ribs)

# ---------------- raised lip at the low end ----------------
lip = (rounded_prism(L, W, 6.0, R_OUT, 17.0)
       .cut(rounded_prism(L - 2*WALL, W - 2*WALL, 6.0, R_IN, 17.0)))
stop = cq.Workplane("XY").box(60, 200, 60, centered=(False, True, False)).translate((54, 0, 0))
lip = lip.intersect(stop)

try:
    lip = lip.faces(">Z").edges().fillet(1.0)
except Exception:
    pass

body = body.union(lip)

# ---------------- trim to outer envelope ----------------
body = body.intersect(outer_env)

# tidy small fillet on tray outer bottom edge
try:
    body = body.faces("<Z").edges().fillet(1.5)
except Exception:
    pass

result = body