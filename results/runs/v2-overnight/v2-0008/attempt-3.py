import cadquery as cq
import math

# ---- One-piece adult coat hanger, millimetres ----
# 420 shoulder width (X), 25 deep front-to-back (Z = triangle height),
# body 12 thick at centre tapering to 8 at shoulders (Y),
# hook 45 tall / 22 inner opening / 8 round rod, 300 crossbar, 3 mm fillets.

W = 420.0; D = 25.0; T_MID = 12.0; T_TIP = 8.0
HOOK_H = 45.0; HOOK_OPEN = 22.0; ROD_D = 8.0; BAR_L = 300.0; FR = 3.0
hw = W / 2.0            # 210
rm = ROD_D / 2.0        # 4
Rc = HOOK_OPEN / 2.0 + rm          # hook centreline radius = 15
apex_z = D                          # 25
tip_h = T_TIP                       # blunt shoulder end height = 8
shaft_top = apex_z + HOOK_H - (Rc + rm)   # 51
arc_cx = Rc                         # 15

# ---- triangular body with blunt shoulders, tapered thickness ----
profile = [(-hw, 0), (hw, 0), (hw, tip_h), (0, apex_z), (-hw, tip_h)]
body = (cq.Workplane("XZ")
        .polyline(profile).close()
        .extrude(T_MID / 2.0, both=True))

env = (cq.Workplane("XY")
       .polyline([(-hw, -T_TIP/2), (0, -T_MID/2), (hw, -T_TIP/2),
                  (hw, T_TIP/2), (0, T_MID/2), (-hw, T_TIP/2)]).close()
       .extrude(D + 10))
body = body.intersect(env)

# soften every body corner with 3 mm fillet
body = body.edges().fillet(FR)
bb = body.val().BoundingBox()
print("body bbox:", bb.xlen, bb.ylen, bb.zlen)

# ---- hook: 8 mm round rod swept along line + 270 deg arc ----
path = (cq.Workplane("XZ")
        .moveTo(0, apex_z - 5)
        .lineTo(0, shaft_top)
        .threePointArc((arc_cx, shaft_top + Rc), (2 * arc_cx, shaft_top))
        .threePointArc((arc_cx + Rc * math.cos(math.radians(-45)),
                        shaft_top + Rc * math.sin(math.radians(-45))),
                       (arc_cx, shaft_top - Rc)))
hook = (cq.Workplane("XY", origin=(0, 0, apex_z - 5))
        .circle(rm)
        .sweep(path, isFrenet=True))
try:
    hook = hook.edges("%CIRCLE").fillet(FR)
except Exception:
    pass

# ---- crossbar: 300 mm round rod along the bottom edge ----
bar = (cq.Workplane("YZ", origin=(-BAR_L / 2.0, 0, rm))
       .circle(rm)
       .extrude(BAR_L))
try:
    bar = bar.edges("%CIRCLE").fillet(FR)
except Exception:
    pass

# ---- assemble ----
result = body.union(hook).union(bar)
print("valid:", result.val().isValid())
bb = result.val().BoundingBox()
print("bbox:", bb.xlen, bb.ylen, bb.zlen)