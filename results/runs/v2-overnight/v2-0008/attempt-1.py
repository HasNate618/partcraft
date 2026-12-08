import cadquery as cq
import math

# ---- Adult coat hanger, one piece, millimetres ----
# Shoulder width 420 (X), depth front-to-back 25 (Z, triangle height),
# body thickness 12 at centre tapering to 8 at the shoulder tips (Y),
# hook 45 tall, 22 inner opening, 8 round rod, crossbar 300 along bottom edge.

W = 420.0          # shoulder width
D = 25.0           # triangle depth (front-to-back)
T_MID = 12.0       # body thickness at centre
T_TIP = 8.0        # body thickness at shoulders
HOOK_H = 45.0      # hook height above apex
HOOK_OPEN = 22.0   # inner opening of hook
ROD_D = 8.0        # round rod diameter (hook + crossbar)
BAR_L = 300.0      # crossbar length
FR = 3.0           # corner fillet radius

hw = W / 2.0                 # 210
rm = ROD_D / 2.0             # 4
Rc = HOOK_OPEN / 2.0 + rm    # hook centreline radius = 15
apex_z = D                   # 25
shaft_top = apex_z + HOOK_H - (Rc + rm)   # 51, centre of hook arc
arc_cx = Rc                  # 15

# ---- triangular body, tapered thickness ----
body = (cq.Workplane("XZ")
        .polyline([(-hw, 0), (hw, 0), (0, apex_z)]).close()
        .extrude(T_MID / 2.0, both=True))

env = (cq.Workplane("XY")
       .polyline([(-hw, -T_TIP/2), (0, -T_MID/2), (hw, -T_TIP/2),
                  (hw, T_TIP/2), (0, T_MID/2), (-hw, T_TIP/2)]).close()
       .extrude(D + 10))
body = body.intersect(env)

# soften body corners (3 mm), with fallbacks
def fillet_all(wp, r):
    try:
        return wp.edges().fillet(r)
    except Exception:
        return wp

body = fillet_all(body, FR)
if len(body.edges().vals()) == 0:
    pass
# fallback: fillet only long edges
try:
    if body.edges().size() > 0:
        body2 = body.edges(">10").fillet(FR)
        body = body2
except Exception:
    pass

# ---- hook: 8 mm round rod, swept along line + 270 deg arc ----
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

# soften hook rod ends
try:
    hook = hook.edges("%CIRCLE").fillet(FR)
except Exception:
    try:
        hook = hook.edges("%CIRCLE").fillet(2.0)
    except Exception:
        pass

# ---- crossbar: 300 mm round rod along bottom edge ----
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
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)