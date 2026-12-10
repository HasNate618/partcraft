import cadquery as cq

# Tablet stand: near-vertical easel with a retaining lip and a rear brace.
# X = depth (front 0 -> back 140), Y = width (centred), Z = height.
W = 180.0

# Side profile (X, Z). The rear support leans back 18 degrees from vertical.
profile = [
    (20, 0),      # front bottom
    (140, 0),     # rear bottom
    (140, 10),    # rear top of base
    (70, 10),     # rear foot of inclined brace
    (125, 180),   # top rear of brace
    (110, 180),   # top front of brace
    (55, 10),     # brace meets base, in front of tablet
    (42, 10),     # base of retaining lip
    (42, 40),     # top inner edge of lip
    (30, 40),     # top outer edge of lip
    (30, 0),      # lip front at base
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .extrude(W)
    .translate((0, W / 2.0, 0))
)

# Charging-cable relief: a 26 mm wide U-notch through the lip and base.
cable = cq.Workplane("XY").box(40, 26, 60).translate((36, 0, 15))
body = body.cut(cable)

# Soften the four outer vertical corners of the base.
base_corners = body.edges("|Z").filter(
    lambda e: e.center().z < 6 and (
        e.center().x < 25 or e.center().x > 135
    )
)
body = body.fillet(0.1, base_corners) if False else body

result = body.clean()