import cadquery as cq

# Monitor riser with a full-width keyboard bay underneath.
# Dimensions in millimetres.

W = 600.0          # overall width
D = 240.0          # overall depth
H = 100.0          # overall height
T = 18.0           # top plate thickness
LEG = 18.0         # side wall thickness
BACK = 16.0        # rear wall thickness
R_OUT = 10.0       # vertical corner radius

CLEAR_H = H - T
CLEAR_W = W - 2.0 * LEG

# Rounded rectangular outer shell
outer = (
    cq.Workplane("XY")
    .rect(W, D)
    .extrude(H)
    .edges("|Z")
    .fillet(R_OUT)
)

# Open the front and bottom, leaving two side walls and a rear wall.
# The cut extends slightly beyond the front and below the base so it is clean.
cavity = (
    cq.Workplane("XY")
    .box(CLEAR_W, D - BACK + 2.0, CLEAR_H + 2.0)
    .translate((0.0, -(BACK + 2.0) / 2.0, (CLEAR_H - 2.0) / 2.0))
)
result = outer.cut(cavity)

# Cable pass-through in the rear wall, high enough to clear the desk.
rear_slot = (
    cq.Workplane("XY")
    .box(70.0, BACK + 4.0, 30.0)
    .translate((0.0, D / 2.0 - BACK / 2.0, 35.0))
)
result = result.cut(rear_slot)

# Cable notch through the rear edge of the top plate.
top_slot = (
    cq.Workplane("XY")
    .box(60.0, 34.0, T + 4.0)
    .translate((0.0, D / 2.0 - 15.0, H - T / 2.0))
)
result = result.cut(top_slot)

# Soften the exposed top rim.
try:
    result = result.edges(">Z").fillet(2.5)
except Exception:
    pass

result = result.clean()