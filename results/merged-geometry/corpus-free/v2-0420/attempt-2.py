import cadquery as cq

# Compact monitor riser / keyboard bridge, sized for a 250 x 210 x 210 mm bed.
# It is shown in use orientation; for printing, flip it over so the top plate
# sits on the build plate and the walls rise upward (no supports needed).

W = 248.0          # overall width
D = 206.0          # overall depth
H = 110.0          # overall height
T = 14.0           # top plate thickness
LEG = 8.0          # side wall thickness
BACK = 8.0         # rear wall thickness
R_OUT = 8.0        # vertical outer corner radius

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
    .box(32.0, 22.0, T + 4.0)
    .translate((0.0, D / 2.0 - 9.0, H - T / 2.0))
)
result = result.cut(top_slot)

# Soften exposed edges.
try:
    result = result.edges(">Z").fillet(2.0)
except Exception:
    pass

result = result.clean()