import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
H        = 100.0     # overall height
R_TOP    = 36.0      # outer radius of the upper straight wall
R_BASE   = 32.0      # outer radius of the flat printing base
R_IN     = 32.0      # inner (cavity) radius  -> 4 mm wall
FLOOR    = 4.0       # bottom thickness
CHAM     = 2.0       # 45 degree bottom chamfer
RIM_CH   = 1.0       # rim chamfer (inside)
R_FIL    = 3.0       # inner bottom fillet
G_DEPTH  = 1.0       # decorative groove depth / radius
G1_Z     = 30.0      # lower groove centre height
G2_Z     = 80.0      # upper groove centre height

# inner bottom fillet: tangent points (R_IN, FLOOR+R_FIL) and (R_IN-R_FIL, FLOOR)
fcx = R_IN - R_FIL
fcz = FLOOR + R_FIL
amid = math.radians(-45.0)
fmx = fcx + R_FIL * math.cos(amid)
fmz = fcz + R_FIL * math.sin(amid)

# ---------------- cross section of the wall (r, z) ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)                      # flat base (sits on the bed)
    .lineTo(R_TOP - (CHAM * (R_TOP - R_BASE) / CHAM) + 2, CHAM)  # placeholder, replaced below
)

# rebuild profile explicitly for clarity
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)                      # flat base
    .lineTo(34, CHAM)                       # 45 deg bottom chamfer -> r=34 at z=2
    .lineTo(R_TOP, 20)                      # gentle self-supporting flare
    .lineTo(R_TOP, G1_Z - G_DEPTH)          # up to lower groove
    .threePointArc((R_TOP - G_DEPTH, G1_Z), (R_TOP, G1_Z + G_DEPTH))
    .lineTo(R_TOP, G2_Z - G_DEPTH)          # up to upper groove
    .threePointArc((R_TOP - G_DEPTH, G2_Z), (R_TOP, G2_Z + G_DEPTH))
    .lineTo(R_TOP, H)                       # outer surface to the rim
    .lineTo(R_IN + RIM_CH, H)               # rim flat
    .lineTo(R_IN, H - RIM_CH)               # inner rim chamfer
    .lineTo(R_IN, FLOOR + R_FIL)            # inner wall down
    .threePointArc((fmx, fmz), (R_IN - R_FIL, FLOOR))   # inner bottom fillet (r=3)
    .lineTo(0, FLOOR)                       # inner floor
    .close()
)

result = profile.revolve(360, (0, 0, 0), (0, 1, 0))