import cadquery as cq
import math

W = 420.0; D = 25.0; T_MID = 12.0; T_TIP = 8.0
HOOK_H = 45.0; HOOK_OPEN = 22.0; ROD_D = 8.0; BAR_L = 300.0; FR = 3.0
hw = W / 2.0; rm = ROD_D / 2.0
Rc = HOOK_OPEN / 2.0 + rm
apex_z = D
shaft_top = apex_z + HOOK_H - (Rc + rm)
arc_cx = Rc

body = (cq.Workplane("XZ")
        .polyline([(-hw, 0), (hw, 0), (0, apex_z)]).close()
        .extrude(T_MID / 2.0, both=True))
bb = body.val().BoundingBox()
print("prism bbox:", bb.xlen, bb.ylen, bb.zlen)

env = (cq.Workplane("XY")
       .polyline([(-hw, -T_TIP/2), (0, -T_MID/2), (hw, -T_TIP/2),
                  (hw, T_TIP/2), (0, T_MID/2), (-hw, T_TIP/2)]).close()
       .extrude(D + 10))
body = body.intersect(env)
bb = body.val().BoundingBox()
print("tapered bbox:", bb.xlen, bb.ylen, bb.zlen, "vol:", body.val().Volume())

body_f = body.edges().fillet(FR)
bb = body_f.val().BoundingBox()
print("filleted bbox:", bb.xlen, bb.ylen, bb.zlen, "vol:", body_f.val().Volume())

result = body_f