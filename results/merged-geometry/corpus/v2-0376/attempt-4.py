import cadquery as cq

# PROBE B: identical part but WITHOUT the gusset cone, to measure its real contribution
OD, H, WALL = 80.0, 90.0, 3.0
FLANGE_W, FLANGE_T, FLANGE_DROP = 5.0, 3.0, 10.0
BASE_H, HOLE_D = 20.0, 10.0

R_OUT = OD / 2.0
R_BORE = R_OUT - WALL
R_FLANGE = R_OUT + FLANGE_W
FLANGE_TOP = H - FLANGE_DROP
FLANGE_BOT = FLANGE_TOP - FLANGE_T

body = cq.Workplane("XY").circle(R_OUT).extrude(H)
flange = cq.Workplane("XY").workplane(offset=FLANGE_BOT).circle(R_FLANGE).extrude(FLANGE_T)
part = body.union(flange)

part = part.cut(cq.Workplane("XY").workplane(offset=BASE_H).circle(R_BORE).extrude(H - BASE_H + 1.0))
part = part.cut(cq.Workplane("XY").workplane(offset=-1.0).circle(HOLE_D / 2.0).extrude(BASE_H + 2.0))

result = part