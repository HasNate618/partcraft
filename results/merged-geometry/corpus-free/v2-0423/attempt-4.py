import cadquery as cq

# ---- parameters (mm) ----
L        = 140.0   # length along the board's bottom edge
W        = 80.0    # base footprint depth (front-to-back) -> wide, stable
W_TOP    = 64.0    # depth at the top face (outer walls slope in ~18 deg)
H        = 24.0    # base height
SLOT_TOP = 26.0    # V opening width at the top face (fits thick boards)
V_BOT    = 5.0     # V floor width -> self-centering for any board thicker than this
FLOOR_Z  = 4.0     # z of the V floor (solid base plate thickness)

# cross-section profile in the YZ plane (y, z):
# one continuous V groove, 27.7 deg off vertical, so a board always wedges on
# both faces at the same height and stands perfectly upright.
pts = [
    (-W/2, 0.0),
    ( W/2, 0.0),
    ( W_TOP/2, H),
    ( SLOT_TOP/2, H),
    ( V_BOT/2, FLOOR_Z),
    (-V_BOT/2, FLOOR_Z),
    (-SLOT_TOP/2, H),
    (-W_TOP/2, H),
]

stand = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(L/2, both=True)      # slot runs right through, open at both ends
)

# soften the top lips / outer top edges
stand = stand.faces(">Z").edges("|X").fillet(2.5)
# slight chamfer on the underside perimeter (clean first layer)
stand = stand.faces("<Z").edges().chamfer(1.0)

# drain holes through the channel floor so the board dries from the bottom
for x in (-48.0, -24.0, 0.0, 24.0, 48.0):
    stand = stand.cut(
        cq.Workplane("XY").workplane(offset=-0.5).center(x, 0).circle(1.5).extrude(5.0)
    )

# recesses for 20 mm self-adhesive anti-slip pads (stand won't walk either)
for sx in (-1, 1):
    for sy in (-1, 1):
        stand = stand.cut(
            cq.Workplane("XY")
            .workplane(offset=-0.01)
            .center(sx * 52.0, sy * 25.0)
            .circle(10.0)
            .extrude(1.6)
        )

result = stand.clean()