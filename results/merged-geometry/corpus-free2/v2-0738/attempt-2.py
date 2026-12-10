import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L, W, H = 200.0, 100.0, 150.0     # overall length / width / height
BASE_T = 6.0                      # solid base
SLOT_W = 18.0                     # slot width (board thickness)
FIN_T  = 7.0                      # web between slots (25 pitch - 18 slot)
N      = 5                        # number of slots
EW     = 3.0                      # 3 mm end walls
TILT   = 10.0                     # slot tilt from vertical
RIM_T  = 3.0                      # 3 mm tray rim wall
RIM_H  = 25.0                     # rim height
FLOOR_MIN = 12.0                  # lowest point of the slanted slot floors

th = math.radians(TILT)
tan, cos, sin = math.tan(th), math.cos(th), math.sin(th)
arr_w = 2*EW + N*SLOT_W + (N-1)*FIN_T          # 124 mm fin-array width

# place the tilted array: equal margins left/right on the 200 mm base
Tz = (BASE_T*tan + H*tan - L + arr_w/cos) / (2*tan)
# local height of the slot floors so their lowest point sits at FLOOR_MIN
f = (FLOOR_MIN - Tz + arr_w*sin) / cos

# ---------------- tilted fin / slot array (built in local frame) ----------------
arr = cq.Workplane("XY").box(arr_w, W, 400, centered=False)
for i in range(N):
    x0 = EW + i*(SLOT_W + FIN_T)
    cut = (cq.Workplane("XY")
           .box(SLOT_W, W + 2, 400, centered=False)
           .translate((x0, -1, f)))
    arr = arr.cut(cut)

# lean the whole comb 10 deg about Y (boards lean towards +X)
arr = arr.rotate((0, 0, 0), (0, 1, 0), TILT).translate((0, 0, Tz))

# trim flat: bottoms sit on the base top (z=6), tops flat at z=150
keep = (cq.Workplane("XY")
        .box(800, 800, H - BASE_T, centered=False)
        .translate((-300, -300, BASE_T)))
arr = arr.intersect(keep)

# ---------------- base plate + shallow rim ----------------
base = cq.Workplane("XY").box(L, W, BASE_T, centered=False)
rim = cq.Workplane("XY").box(L, W, RIM_H, centered=False)
rim = rim.cut(cq.Workplane("XY")
              .box(L - 2*RIM_T, W - 2*RIM_T, RIM_H + 10, centered=False)
              .translate((RIM_T, RIM_T, BASE_T)))

# small edge break on the rim + fin tops so nothing is razor sharp
try:
    result = base.union(rim).union(arr)
    result = result.edges(cq.selectors.NearestToPointSelector((100, 50, 150))).chamfer(0.8)
except Exception:
    result = base.union(rim).union(arr)