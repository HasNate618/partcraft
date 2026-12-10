import cadquery as cq
import math

# ---- parameters (mm) ----
W      = 100.0   # overall width  (Y)
D      = 75.0    # overall depth  (X)
H      = 100.0   # overall height (Z)
BASE_T = 10.0    # base slab thickness
WALL   = 5.0     # wall / lip thickness
LIP_H  = 15.0    # lip height above base top
SLOT_W = 22.0    # slot width (horizontal) at slot floor
ANG    = 68.0    # lean angle from horizontal
GAP_W  = 12.0    # cable gap width

tanA = math.tan(math.radians(ANG))
run  = (H - BASE_T) / tanA          # horizontal run of the inclined face

x_lo = D - WALL - SLOT_W            # inclined face at the slot floor
x_hi = x_lo - run                   # inclined face at the top

profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, BASE_T + LIP_H),
    (D - WALL, BASE_T + LIP_H),
    (D - WALL, BASE_T),
    (x_lo, BASE_T),
    (x_hi, H),
    (0.0, H),
]

body = cq.Workplane("XZ").polyline(profile).close().extrude(W / 2.0, both=True)

# cable gap through the base, open at the front face
cut_base = (
    cq.Workplane("XY")
    .box(D + 1.0 - x_lo, GAP_W, BASE_T + 1.0, centered=(False, True, False))
    .translate((x_lo, 0.0, -1.0))
)
# cable gap through the front lip
cut_lip = (
    cq.Workplane("XY")
    .box(WALL + 1.0, GAP_W, LIP_H + 1.0, centered=(False, True, False))
    .translate((D - WALL, 0.0, BASE_T))
)

stand = body.cut(cut_base).cut(cut_lip)

# soften the top of the back support and the lip so the phone slides in cleanly
stand = stand.faces(">Z").edges().chamfer(2.0)

lip_top = cq.selectors.BoxSelector(
    (-1.0, -W / 2 - 1.0, BASE_T + LIP_H - 0.5),
    (D + 1.0, W / 2 + 1.0, BASE_T + LIP_H + 0.5),
)
stand = stand.faces(lip_top).edges().chamfer(1.5)

result = stand