import cadquery as cq
import math

# ---- dimensions (mm) ----
D = 40.0
R = D / 2.0
H = 24.0
BORE_D = 6.4
BORE_R = BORE_D / 2.0
TOP_T = 3.0
BORE_DEPTH = H - TOP_T            # 21.0 deep blind bore -> 3 mm top
SET_D = 4.0
SET_Z = 12.0                      # set screw axis height above base
BOT_CH = 1.5                      # bottom edge chamfer
N_KNURL = 36                      # straight knurl flutes

# ---- body with chamfered bottom edge ----
body = cq.Workplane("XY").circle(R).extrude(H)
body = body.faces("<Z").edges().chamfer(BOT_CH)

# ---- blind bore from the bottom, with lead-in chamfer ----
bore_cyl = (
    cq.Workplane("XY").workplane(offset=0.5).circle(BORE_R).extrude(BORE_DEPTH - 0.5)
)
bore_lead = (
    cq.Workplane("XY").workplane(offset=-0.1).circle(BORE_R + 0.5)
    .workplane(offset=0.6).circle(BORE_R).loft()
)
body = body.cut(bore_cyl.union(bore_lead))

# ---- straight knurl: vertical grooves around the rim ----
groove_r = 1.5
groove_d = R + 0.8                # cut depth = 1.5 - 0.8 = 0.7 mm
pts = [
    (groove_d * math.cos(2 * math.pi * i / N_KNURL),
     groove_d * math.sin(2 * math.pi * i / N_KNURL))
    for i in range(N_KNURL)
]
grooves = (
    cq.Workplane("XY").workplane(offset=-1.0)
    .pushPoints(pts).circle(groove_r).extrude(H + 2.0)
)
body = body.cut(grooves)

# ---- radial set screw hole (one side, through wall into bore) ----
screw = (
    cq.Workplane("YZ").center(0, SET_Z).circle(SET_D / 2.0).extrude(R + 2.0)
)
body = body.cut(screw)

result = body