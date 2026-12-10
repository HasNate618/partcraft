import cadquery as cq

# ---------------- dimensions (mm) ----------------
W        = 80.0          # overall width of the clamp (X)
GAP      = 40.0          # internal gap for the 38 mm door top (+2 mm clearance)
WALL     = 4.0           # wall thickness
DEPTH    = GAP + 2 * WALL   # 48 overall depth (Y)
H        = 34.0          # overall height (Z)
TOP_T    = 4.0           # top plate thickness
LEG_H    = H - TOP_T     # 30 mm legs

HOOK_W   = 8.0           # hook bar width
HOOK_T   = 7.0           # hook arm thickness (vertical)
HOOK_PROJ= 20.0          # forward projection
TIP_RISE = 8.0           # upturned tip height above the arm
TIP_T    = 7.0           # upturned tip thickness
PITCH    = 25.0          # hook centre-to-centre distance

SCREW_D  = 5.0           # thumbscrew hole
SCREW_Z  = 22.0

# ---------------- clamping bracket (inverted U) ----------------
body = cq.Workplane("XY").box(W, DEPTH, H, centered=(True, False, False))

inner = (cq.Workplane("XY")
         .box(W + 2.0, GAP, LEG_H, centered=(True, True, False))
         .translate((0, WALL + GAP / 2.0, 0)))
body = body.cut(inner)

# ---------------- two forward hooks ----------------
for sx in (-1.0, 1.0):
    x0 = sx * PITCH / 2.0
    # horizontal arm, underside flush with the leg bottoms (prints support-free)
    arm = (cq.Workplane("XY")
           .box(HOOK_W, HOOK_PROJ + 2.0, HOOK_T, centered=(True, False, False))
           .translate((x0, -HOOK_PROJ, 0.0)))
    # upturned tip at the far end
    tip = (cq.Workplane("XY")
           .box(HOOK_W, TIP_T, TIP_RISE + 1.0, centered=(True, False, False))
           .translate((x0, -HOOK_PROJ, HOOK_T - 1.0)))
    body = body.union(arm).union(tip)

# ---------------- 5 mm thumbscrew hole through the front face ----------------
hole = cq.Workplane(obj=cq.Solid.makeCylinder(
    SCREW_D / 2.0, 12.0, cq.Vector(0, -6.0, SCREW_Z), cq.Vector(0, 1, 0)))
body = body.cut(hole)

result = body