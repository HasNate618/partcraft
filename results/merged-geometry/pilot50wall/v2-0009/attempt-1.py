import cadquery as cq

# ---- dimensions (mm) ----
DIA    = 108.0   # outer diameter -> seats mugs with bases up to ~96 mm
HEIGHT = 8.0
RIM_W  = 6.0     # solid rim width around the mug seat
WELL_D = 2.2     # depth of the recessed mug seat
CHAM   = 1.5     # outer top chamfer

WELL_R = DIA / 2.0 - RIM_W          # 48.0
FLOOR_Z = HEIGHT - WELL_D           # 5.8

# ---- main disc ----
coaster = cq.Workplane("XY").circle(DIA / 2.0).extrude(HEIGHT)

# soften the outer top edge (45 deg, self-supporting in print)
coaster = coaster.faces(">Z").edges().chamfer(CHAM)

# ---- recessed seat so the mug can't slide off ----
coaster = (
    coaster.faces(">Z")
    .workplane()
    .circle(WELL_R)
    .cutBlind(-WELL_D)
)

# ---- concentric drainage / airflow grooves in the seat floor ----
for r in (16.0, 28.0, 40.0):
    groove = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR_Z)
        .circle(r + 0.7)
        .circle(r - 0.7)
        .extrude(0.8)
    )
    coaster = coaster.cut(groove)

# ---- anti-slip ring groove on the underside ----
foot_groove = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(41.0)
    .circle(35.0)
    .extrude(1.8)          # cuts 0.8 mm up into the bottom face
)
coaster = coaster.cut(foot_groove)

result = coaster