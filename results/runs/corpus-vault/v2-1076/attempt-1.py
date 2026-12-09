import cadquery as cq
from math import tan, radians

# ---------------- parameters (mm) ----------------
PITCH = 0.75                 # M22 x 0.75
D_MAJOR = 22.0               # internal thread major dia (groove root)
D_MINOR = 21.2               # internal thread minor dia (bore surface)
R_MAJOR = D_MAJOR / 2.0      # 11.0
R_BORE = D_MINOR / 2.0       # 10.6
OD = 26.0
R_OUT = OD / 2.0             # 13.0
HEIGHT = 10.0                # total cap height
TOP_T = 2.0                  # closed-end plate thickness
KNURL_H = 8.0                # knurled grip height
KNURL_Z0 = 1.0               # knurl starts 1 mm above the bed face
N_FLUTES = 30
FLUTE_DEPTH = 0.5

# 60 degree metric thread groove widths (trapezoidal profile)
FLANK = tan(radians(30.0))
R_PITCH = (D_MAJOR - 0.6495 * PITCH) / 2.0
W_PITCH = PITCH / 2.0
W_BORE = W_PITCH + 2.0 * FLANK * (R_PITCH - R_BORE)   # groove width at bore surface
W_TIP = W_PITCH - 2.0 * FLANK * (R_MAJOR - R_PITCH)   # groove width at root

# ---------------- body: closed-end cup ----------------
body = cq.Workplane("XY").circle(R_OUT).extrude(HEIGHT)

# blind bore (2 mm closed end left at the bottom)
bore = (
    cq.Workplane("XY")
    .workplane(offset=TOP_T)
    .circle(R_BORE)
    .extrude(HEIGHT - TOP_T + 1.0)
)
body = body.cut(bore)

# ---------------- internal M22 x 0.75 thread ----------------
Z_START = 2.5                       # thread starts above the closed end
THREAD_LEN = 8.0                    # runs past the rim so the entry is fully formed
helix = cq.Wire.makeHelix(PITCH, THREAD_LEN, R_BORE, center=(0, 0, Z_START))

prof = (
    cq.Workplane("XZ")
    .polyline(
        [
            (R_BORE, Z_START - W_BORE / 2.0),
            (R_BORE, Z_START + W_BORE / 2.0),
            (R_MAJOR, Z_START + W_TIP / 2.0),
            (R_MAJOR, Z_START - W_TIP / 2.0),
        ],
        close=True,
    )
)
thread = prof.sweep(helix, isFrenet=True)
body = body.cut(thread)

# ---------------- straight knurl (vertical flutes) ----------------
flute = (
    cq.Workplane("XY")
    .polyline(
        [
            (R_OUT - FLUTE_DEPTH, 0.0),          # V apex, 0.5 mm deep
            (R_OUT + 1.5, FLUTE_DEPTH + 1.0),    # cutter exits beyond the OD
            (R_OUT + 1.5, -(FLUTE_DEPTH + 1.0)),
        ],
        close=True,
    )
    .extrude(KNURL_H)
    .translate((0, 0, KNURL_Z0))
)

cutters = [flute.rotate((0, 0, 0), (0, 0, 1), i * 360.0 / N_FLUTES) for i in range(N_FLUTES)]
knurl = cutters[0]
for c in cutters[1:]:
    knurl = knurl.union(c)
body = body.cut(knurl)

# ---------------- edge breaks ----------------
body = body.faces(">Z").chamfer(0.5)      # top rim
body = body.faces("<Z").chamfer(0.4)      # bed face edge

result = body