import cadquery as cq
import math

L = 80.0          # length along the rail (Y)
Ro = 34.0         # outer radius (28 + 6 wall)
Ri = 28.0         # bore radius (56 mm ID)
MOUTH = 40.0      # clear mouth opening at the front
EAR_W = 10.0      # ear width along Y
EAR_X0, EAR_X1 = 20.0, 32.0
EAR_Z0, EAR_Z1 = 12.0, 38.0
BOLT_D = 6.0
BOLT_Z = 31.0

# --- outer body: 68 mm cylinder along Y
body = (
    cq.Workplane("XZ")
    .circle(Ro)
    .extrude(L / 2.0, both=True)
)

# --- ears (lugs) on both sides of the opening
for s in (1.0, -1.0):
    ear = (
        cq.Workplane("XY")
        .box(EAR_X1 - EAR_X0, EAR_W, EAR_Z1 - EAR_Z0)
        .translate((s * (EAR_X0 + EAR_X1) / 2.0, 0.0, (EAR_Z0 + EAR_Z1) / 2.0))
    )
    body = body.union(ear)

# --- bore
bore = (
    cq.Workplane("XZ")
    .circle(Ri)
    .extrude(L / 2.0 + 2.0, both=True)
)
body = body.cut(bore)

# --- C mouth: clear 40 mm slot from the front (+Z)
slot = (
    cq.Workplane("XY")
    .box(MOUTH, L + 4.0, 60.0)
    .translate((0.0, 0.0, 30.0))
)
body = body.cut(slot)

# --- 6 mm bolt holes through the ears, axis along X
for s in (1.0, -1.0):
    hole = (
        cq.Workplane("YZ")
        .circle(BOLT_D / 2.0)
        .extrude(EAR_X1 - EAR_X0 + 4.0, both=True)
        .translate((s * (EAR_X0 + EAR_X1) / 2.0, 0.0, BOLT_Z))
    )
    body = body.cut(hole)

result = body