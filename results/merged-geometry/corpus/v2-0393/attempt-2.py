import cadquery as cq
import math

D = math.radians(12.0)
T, C = math.tan(D), math.cos(D)

BASE_W, BASE_F, BASE_R, BASE_T = 110.0, -16.0, 48.0, 9.0
WALL_T, WALL_H = 9.0, 70.0
LIP_T, LIP_H = 9.0, 18.0
SLOT = 14.0

wf_y = BASE_R - WALL_T / C          # wall front face at base level
lr_y = wf_y - SLOT / C              # lip rear face at base level
lf_y = lr_y - LIP_T / C             # lip front face at base level

# side profile (Y, Z)
pts = [
    (BASE_F, 0.0),
    (BASE_R, 0.0),
    (BASE_R, BASE_T),
    (BASE_R + WALL_H * T, BASE_T + WALL_H),
    (BASE_R + WALL_H * T - WALL_T / C, BASE_T + WALL_H),
    (wf_y, BASE_T),
    (lr_y, BASE_T),
    (lr_y + LIP_H * T, BASE_T + LIP_H),
    (lr_y + LIP_H * T - LIP_T / C, BASE_T + LIP_H),
    (lf_y, BASE_T),
    (BASE_F, BASE_T),
]

result = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(BASE_W)
    .translate((-BASE_W / 2.0, 0, 0))
)

# charging-cable notch through the back wall (18 mm wide, floor to 22 mm)
result = result.cut(
    cq.Workplane("XY").box(18.0, 40.0, 14.0).translate((0, 45.0, 15.0))
)

# non-slip grip grooves in the underside
for yc in (-8.0, 6.0, 20.0, 34.0):
    result = result.cut(
        cq.Workplane("XY").box(BASE_W + 12.0, 8.0, 3.0).translate((0, yc, 0.0))
    )

# rounded front corners of the base
for box in [((50, -17, -1), (56, -15, 10)), ((-56, -17, -1), (-50, -15, 10))]:
    result = result.edges(cq.selectors.BoxSelector(*box)).fillet(10.0)
# small round on the rear corners
for box in [((50, 47, -1), (56, 49, 10)), ((-56, 47, -1), (-50, 49, 10))]:
    result = result.edges(cq.selectors.BoxSelector(*box)).fillet(4.0)

# blend lip / wall into the base
result = result.edges(
    cq.selectors.BoxSelector((-6, 14.5, 8.0), (6, 16.2, 10.0))
).fillet(2.5)
result = result.edges(
    cq.selectors.BoxSelector((-6, 23.8, 8.0), (6, 25.3, 10.0))
).fillet(2.5)
result = result.edges(
    cq.selectors.BoxSelector((-6, 38.0, 8.0), (6, 39.6, 10.0))
).fillet(2.5)

# rounded top edges of the back wall and the front lip
result = result.faces(">Z").fillet(3.0)
result = result.faces(
    cq.selectors.NearestToPointSelector((0, 23.7, BASE_T + LIP_H))
).fillet(2.5)