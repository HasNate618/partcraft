import cadquery as cq

# ---------------------------------------------------------------------------
# Monitor-top headphone hook
#   The part straddles the top edge of an LCD monitor: a compliant U-clamp
#   grips the panel, and a forward/upward swept arm gives the headphone
#   headband something to hang on.
#   Coordinates: +Z up, +Y towards the back of the monitor, X = width
#   The monitor's top edge plane is Z = 0, panel front face at Y = -GAP/2
# ---------------------------------------------------------------------------

W        = 34.0     # width along the monitor's top edge (X)
GAP      = 15.0     # clear cavity for the monitor panel edge
T_FRONT  = 3.5      # front plate wall thickness
T_BACK   = 2.5      # rear (compliant) wall thickness
BRIDGE   = 4.0      # top bridge thickness
F_DROP   = 48.0     # how deep the front plate hangs below the top edge
B_DROP   = 40.0     # how deep the rear wall hangs
HOOK_T   = 3.5      # hook arm thickness
HOOK_ANG = 38.0     # hook arm rise angle (deg from horizontal)
HOOK_RUN = 30.0     # horizontal reach of the hook arm

yf = -GAP / 2.0             # -7.5  front inner face
yb =  GAP / 2.0             # +7.5  rear inner face
yfo = yf - T_FRONT          # -11.0 front outer face
ybo = yb + T_BACK           # +10.0 rear outer face

# ---------------------------------------------------------------------------
# 1. the U clamp: outer block minus the panel cavity
# ---------------------------------------------------------------------------
y_mid = (yfo + ybo) / 2.0
y_len = ybo - yfo
z_low, z_high = -F_DROP - 6.0, BRIDGE
clamp = (
    cq.Workplane("XY")
    .box(W, y_len, z_high - z_low)
    .translate((0, y_mid, (z_high + z_low) / 2.0))
)
# cavity: full width through, from the open bottom up to the bridge underside
cav_z_low = -F_DROP - 10.0
clamp = clamp.cut(
    cq.Workplane("XY")
    .box(W + 4.0, GAP, 0.0 - cav_z_low)
    .translate((0, 0, (0.0 + cav_z_low) / 2.0))
)
# trim the rear wall back to B_DROP
clamp = clamp.cut(
    cq.Workplane("XY")
    .box(W + 4.0, 12.0, 40.0)
    .translate((0, ybo + 6.0 - 1.0, -B_DROP - 20.0))
)

# ---------------------------------------------------------------------------
# 2. the hook arm: a slab rotated about X, welded onto the front plate bottom
# ---------------------------------------------------------------------------
ang = HOOK_ANG * 3.14159265358979 / 180.0
# top surface of the arm starts at the front plate outer face, low down
p_start = cq.Vector(0, yfo, -(F_DROP - 4.0))
arm = (
    cq.Workplane("XY")
    .box(W, HOOK_RUN + 8.0, HOOK_T)         # centred, then shifted so it starts at p_start
    .translate((0, (HOOK_RUN + 8.0) / 2.0, -HOOK_T / 2.0))
)
arm = arm.rotate((0, 0, 0), (1, 0, 0), -HOOK_ANG)   # tilt up going forward (-Y)
arm = arm.translate((0, yfo, -(F_DROP - 4.0)))

# ---------------------------------------------------------------------------
# 3. upturned tip at the far end of the arm
# ---------------------------------------------------------------------------
tip_base = cq.Vector(0, yfo - (HOOK_RUN - 2.0) * 0.98, -(F_DROP - 4.0) + (HOOK_RUN - 2.0) * 0.75)
tip = (
    cq.Workplane("XY")
    .box(W, HOOK_T + 1.0, 14.0)
    .translate((0, tip_base.y - 2.0, tip_base.z + 6.0))
)

result = clamp.union(arm).union(tip)