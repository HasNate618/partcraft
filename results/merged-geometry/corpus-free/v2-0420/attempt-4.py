import cadquery as cq

# Compact monitor riser / keyboard bridge, sized for a 250 x 210 x 210 mm bed.
# Shown in use orientation; for printing, flip it so the top plate rests on
# the build plate and the legs rise upward. No supports are required.

W = 248.0          # overall width
D = 208.0          # overall depth
H = 110.0          # overall height
T = 14.0           # top plate thickness
LEG = 7.0          # side wall thickness
BACK = 8.0         # rear wall thickness
R_OUT = 3.0        # vertical outer corner radius

CLEAR_H = H - T
CLEAR_W = W - 2.0 * LEG

# Rounded outer shell
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# Cut the front and bottom open, leaving two side walls and a rear wall.
cavity = (
    cq.Workplane("XY")
    .box(CLEAR_W, D - BACK + 2.0, CLEAR_H + 2.0)
    .translate((0.0, -(BACK + 2.0) / 2.0, (CLEAR_H - 2.0) / 2.0))
)
result = outer.cut(cavity)

# Rear cable pass-through.
rear_slot = (
    cq.Workplane("XY")
    .box(36.0, BACK + 4.0, 18.0)
    .translate((0.0, D / 2.0 - BACK / 2.0, 40.0))
)
result = result.cut(rear_slot)

# Cable notch through the rear edge of the top plate.
top_slot = (
    cq.Workplane("XY")
    .box(32.0, 22.0, T + 2.0)
    .translate((0.0, D / 2.0 - 9.0, H - T / 2.0 + 1.0))
)
result = result.cut(top_slot)

# Shallow pads under the legs for adhesive rubber feet.
for x in (-(W / 2.0 - LEG / 2.0), W / 2.0 - LEG / 2.0):
    for y in (-(D / 2.0 - 30.0), D / 2.0 - 30.0):
        pad = (
            cq.Workplane("XY")
            .circle(2.5)
            .extrude(1.5)
            .translate((x, y, -0.5))
        )
        result = result.cut(pad)

# Slightly soften the top rim while keeping the front side-wall edges robust.
try:
    result = result.edges(">Z").fillet(1.5)
except Exception:
    pass

result = result.clean()