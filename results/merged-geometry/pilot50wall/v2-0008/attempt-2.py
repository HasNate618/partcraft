import cadquery as cq

# ---- parameters (mm) -------------------------------------------------------
W, H, T = 120.0, 60.0, 5.0          # wall plate
CORNER_R = 5.0
HOLE_D, HOLE_X, HOLE_Z = 4.0, 50.0, 20.0

HOOK_PITCH = 35.0                    # centre-to-centre hook spacing
HOOK_W     = 10.0                    # hook width (X)
ARM_H      = 8.0                     # hook bar height (Z)
REACH      = 30.0                    # forward projection from plate front face
TIP_T      = 7.0                     # thickness of the up-turned retaining lip (Y)
TIP_H      = 18.0                    # height of the up-turn (Z)
ARM_Z0     = -16.0                   # bottom of the hook bar

# ---- plate: 120 x 60 x 5 with rounded corners -----------------------------
result = (cq.Workplane("XZ")
          .rect(W, H)
          .vertices().fillet(CORNER_R)
          .extrude(T)                       # normal of XZ is -Y -> y = -5..0
          .translate((0.0, T, 0.0)))        # y = 0..5  (y=0 is the wall face)

# ---- two 4 mm mounting holes at the top corners ---------------------------
for x in (-HOLE_X, HOLE_X):
    drill = cq.Solid.makeCylinder(HOLE_D / 2.0, T + 10.0,
                                  cq.Vector(x, -5.0, HOLE_Z),
                                  cq.Vector(0.0, 1.0, 0.0))
    result = result.cut(cq.Workplane(obj=drill))

# ---- three forward-facing hooks (bar forward + up-turned tip) -------------
for x in (-HOOK_PITCH, 0.0, HOOK_PITCH):
    arm = (cq.Workplane("XY")
           .box(HOOK_W, REACH, ARM_H)
           .translate((x, T + REACH / 2.0, ARM_Z0 + ARM_H / 2.0)))
    tip = (cq.Workplane("XY")
           .box(HOOK_W, TIP_T, TIP_H)
           .translate((x, T + REACH - TIP_T / 2.0, ARM_Z0 + TIP_H / 2.0)))
    result = result.union(arm.union(tip))

result = result.clean()

# ---- deburr / soften all edges (falls back gracefully) --------------------
for r in (1.2, 0.8, 0.5):
    try:
        result = result.edges().fillet(r)
        break
    except Exception:
        continue

result = result.clean()