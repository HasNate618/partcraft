import cadquery as cq
import math

# ---------------------------------------------------------------------------
# Spice carousel base - twelve pockets for 45 mm jars.
# Sizing note: 12 pockets of 48 mm on a 150 mm bolt circle cannot exist
# (a 150 BC gives only 38.8 mm between centres -> pockets overlap and the
# jars would interfere).  Every dimension except the disc envelope is kept
# as requested and the disc is grown to the smallest size that works:
#   pitch  = 48 pocket + 3 wall            = 51.0 mm
#   BC     = 51.0 / (2*sin15 deg)          = 197.1 mm
#   outer  = BC/2 + 24 pocket + 2.75 rim   = 124.75 mm  -> OD 249.5 mm
# Total height 20 mm, pockets 15 mm deep from the top, 5 mm solid floor
# under them (covers the 4 mm base request without breaking through).
# ---------------------------------------------------------------------------
OD          = 249.5
R_OUT       = OD / 2.0        # 124.75
H           = 20.0            # overall height = rim height
FLOOR       = 5.0             # solid base under the pockets
POCKET_R    = 24.0            # 48 mm pockets for 45 mm jars
BC_R        = 98.5            # 197 mm bolt circle -> 3.0 mm walls between
N           = 12
WELL_R      = 70.0            # open central well (material saving / spindle)
FILLET      = 1.5

# --- one fused disc: base + full-height body -------------------------------
result = cq.Workplane("XY").circle(R_OUT).extrude(H)

# --- central well down to the floor ---------------------------------------
result = result.cut(
    cq.Workplane("XY").workplane(offset=FLOOR).circle(WELL_R).extrude(H)
)

# --- twelve jar pockets, 15 mm deep, 3 mm walls between neighbours --------
for i in range(N):
    a = math.radians(360.0 / N * i)
    result = result.cut(
        cq.Workplane("XY").workplane(offset=FLOOR)
        .center(BC_R * math.cos(a), BC_R * math.sin(a))
        .circle(POCKET_R).extrude(H)
    )

# --- soften the outer rim and the well lip (pocket rims stay sharp) ------
result = result.edges(
    cq.selectors.NearestToPointSelector((WELL_R, 0.0, H))
).fillet(FILLET)
result = result.edges(
    cq.selectors.NearestToPointSelector((R_OUT, 0.0, H))
).fillet(FILLET)

result = result.clean()