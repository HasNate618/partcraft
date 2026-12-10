import cadquery as cq
import math

# ---------------- parameters (mm)
W, D, T = 300.0, 260.0, 10.0      # base footprint / thickness
WALL = 6.0                         # structural wall thickness
H_FRONT = 180.0                    # front cradle top height
H_REAR = 120.0                     # rear arm height
R_CRADLE = 40.0                    # U-cradle radius
PAD = 15.0                         # padded contact thickness
TILT = 25.0                        # rear arm angle from vertical

# ---------------- 1. base plate 300 x 260 x 10
base = cq.Workplane("XY").box(W, D, T, centered=(True, True, False))
base = base.edges("|Z").fillet(18.0)

# 4 x 20 mm feet recesses, 4 mm deep
for sx in (-1, 1):
    for sy in (-1, 1):
        base = base.cut(
            cq.Workplane("XY").center(sx * 110.0, sy * 95.0).circle(10.0).extrude(4.0)
        )

# ---------------- 2. front legs: 6 mm wall with arched opening
wall = (
    cq.Workplane("XY")
    .box(260.0, WALL, 125.0, centered=(True, True, False))
    .translate((0.0, -40.0, 5.0))
)
# opening: rectangle + elliptical arch -> two legs joined by an arch
op_rect = cq.Workplane("XZ").center(0.0, 30.0).rect(180.0, 40.0).extrude(20.0, both=True)
op_arch = cq.Workplane("XZ").center(0.0, 50.0).ellipse(90.0, 50.0).extrude(20.0, both=True)
wall = wall.cut(op_rect).cut(op_arch)

# ---------------- 3. front U cradle (R40 groove, 15 mm padded walls)
# outer profile: 45 deg flare for support-free printing, 15 mm wall around groove
prof = [
    (-55.0, 125.0),
    (-25.0, 125.0),
    (15.0, 165.0),
    (15.0, 180.0),
    (-95.0, 180.0),
    (-95.0, 165.0),
]
trough = cq.Workplane("YZ").polyline(prof).close().extrude(260.0).translate((-130.0, 0, 0))
groove = cq.Workplane("YZ").center(-40.0, H_FRONT).circle(R_CRADLE).extrude(150.0, both=True)
trough = trough.cut(groove)

# ---------------- 4. rear support arm, 25 deg from vertical, padded neck rest
L = (H_REAR - 12.0) / math.cos(math.radians(TILT))
arm = cq.Workplane("XY").box(90.0, 30.0, L, centered=(True, True, False))
# shallow neck groove in the top pad (15 mm pad zone, 6 mm deep)
glen = 60.0
groove_solid = cq.Solid.makeCylinder(
    20.0, glen, cq.Vector(0.0, -glen / 2.0, L + 14.0), cq.Vector(0.0, 1.0, 0.0)
)
arm = arm.cut(cq.Workplane("XY").add(groove_solid))
arm = arm.rotate((0, 0, 0), (1, 0, 0), -TILT).translate((0.0, 60.0, 12.0))

# ---------------- 5. one connected piece
result = base.union(wall).union(trough).union(arm).clean()
result = cq.Workplane("XY").newObject([result.val().scale(0.8)])  # TEST ONLY