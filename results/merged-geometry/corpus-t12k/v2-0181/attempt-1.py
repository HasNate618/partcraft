import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
D_OUT_BASE   = 110.0   # widest diameter, at the base
D_OUT_TOP    = 96.0    # diameter at the rim (96 - 90 = 2*3 rim thickness)
D_INNER      = 90.0    # inner bowl diameter
H_TOTAL      = 30.0    # overall height, feet included
FOOT_H       = 4.0     # foot height
RIM_T        = 3.0     # rim thickness
Z_FLOOR_EDGE = 12.0    # floor height at the wall
Z_FLOOR_CTR  = 8.0     # floor height at the centre
D_DRAIN      = 6.0     # central drain hole
NOTCH_W      = 20.0    # spout notch width
NOTCH_DEPTH  = 8.0     # spout notch depth below the rim
FOOT_D       = 6.0     # foot width (round pads)
FOOT_R       = 46.0    # foot pitch radius

r_base = D_OUT_BASE / 2.0   # 55.0
r_top  = D_OUT_TOP / 2.0    # 48.0
r_in   = D_INNER / 2.0      # 45.0
r_dr   = D_DRAIN / 2.0      # 3.0

# ---------------- body: revolved cross-section ----------------
profile = [
    (0.0,      FOOT_H),          # bottom centre
    (r_base,   FOOT_H),          # bottom outer corner
    (r_top,    H_TOTAL),         # rim outer corner (flared wall)
    (r_top - RIM_T, H_TOTAL),    # rim inner corner  -> 3 mm rim
    (r_in,     Z_FLOOR_EDGE),    # inner wall meets sloped floor
    (r_dr,     Z_FLOOR_CTR),     # floor at drain hole
    (0.0,      Z_FLOOR_CTR),     # floor centre
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- central 6 mm drain hole ----------------
drain = (
    cq.Workplane("XY")
    .circle(r_dr)
    .extrude(Z_FLOOR_CTR + 5.0)
)
body = body.cut(drain)

# ---------------- four 6 mm feet, 4 mm tall ----------------
for ang in (45.0, 135.0, 225.0, 315.0):
    x = FOOT_R * math.cos(math.radians(ang))
    y = FOOT_R * math.sin(math.radians(ang))
    foot = (
        cq.Workplane("XY")
        .center(x, y)
        .circle(FOOT_D / 2.0)
        .extrude(FOOT_H + 1.0)   # 1 mm overlap into the base
    )
    body = body.union(foot)

# ---------------- 20 mm spout notch in the rim ----------------
notch = (
    cq.Workplane("XY")
    .box(14.0, NOTCH_W, NOTCH_DEPTH + 2.0)
    .translate((r_top - 2.0, 0.0, H_TOTAL - NOTCH_DEPTH + (NOTCH_DEPTH + 2.0) / 2.0))
)
body = body.cut(notch)

result = body