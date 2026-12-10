import cadquery as cq

# ---------------------------------------------------------------
# Phone stand for a windowsill - side profile extruded across width
# Print orientation: as modelled, flat bottom on the bed, no supports
# ---------------------------------------------------------------
W          = 85.0    # overall width (Y)
LIP_T      = 12.0    # front lip thickness (X)
LIP_H      = 24.0    # front lip height
LIP_CH     = 4.0     # chamfer on the lip's front top edge
SHELF_Z    = 6.0     # floor of the phone groove
RAMP_X     = 19.0    # where the backrest ramp meets the shelf
TOP_Z      = 56.0    # top of the backrest
TOP_BACK_X = 44.0    # back edge of the flat top
BASE_BACK_X= 70.0    # back of the base
SLOT_W     = 14.0    # charging cable slot width
SLOT_H     = 8.0     # cable slot height above the bottom face

RAMP_TOP_X = RAMP_X + (TOP_Z - SHELF_Z) * 0.36397   # 20 deg lean from vertical

profile = [
    (0.0,        0.0),
    (0.0,        LIP_H - LIP_CH),
    (LIP_CH,     LIP_H),
    (LIP_T,      LIP_H),
    (LIP_T,      SHELF_Z),
    (RAMP_X,     SHELF_Z),
    (RAMP_TOP_X, TOP_Z),
    (TOP_BACK_X, TOP_Z),
    (BASE_BACK_X,0.0),
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(W / 2.0, both=True)
)

# charging cable relief: notch through the front lip into the groove
cable = (
    cq.Workplane("XY")
    .box(RAMP_X + 4.0, SLOT_W, SLOT_H + 2.0, centered=False)
    .translate((-1.0, -SLOT_W / 2.0, -1.0))
)

result = body.cut(cable)