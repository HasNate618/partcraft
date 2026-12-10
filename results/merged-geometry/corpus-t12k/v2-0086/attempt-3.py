import cadquery as cq
import math

# ---- parameters (mm) ----
plate_r = 35.0          # 70 mm round backplate
plate_t = 5.0
hook_len = 100.0        # projection from wall face
arm_w = 30.0            # cradle width
arm_t = 8.0             # arm / cradle wall thickness
ri = 20.0               # inner radius of cradle curve
ro = ri + arm_t         # outer radius
zc = ri + arm_t / 2.0   # arc centre height (inner bottom at +arm_t/2)
yc = hook_len - ro      # 72 -> outermost point at y = 100
y0 = 2.0                # start inside the backplate (clean union)
sweep = 130.0           # deg of cradle curl

a1 = math.radians(-90.0 + sweep)
am = math.radians(-90.0 + sweep / 2.0)

def pol(r, a):
    return (yc + r * math.cos(a), zc + r * math.sin(a))

outer_end = pol(ro, a1)
outer_mid = pol(ro, am)
inner_end = pol(ri, a1)
inner_mid = pol(ri, am)

# ---- hook: profile in YZ plane, extruded 30 mm along X ----
hook = (cq.Workplane("YZ")
        .moveTo(y0, -arm_t / 2)
        .lineTo(yc, -arm_t / 2)
        .threePointArc(outer_mid, outer_end)
        .lineTo(inner_end[0], inner_end[1])
        .threePointArc(inner_mid, (yc, arm_t / 2))
        .lineTo(y0, arm_t / 2)
        .close()
        .extrude(arm_w))
hook = hook.edges("|Y").fillet(3.0)
hook = hook.translate((-arm_w / 2.0, 0, 0))

# ---- backplate with two 5 mm countersunk holes ----
plate = (cq.Workplane("XY")
         .circle(plate_r).extrude(plate_t)
         .faces(">Z").workplane()
         .pushPoints([(0, 22.0), (0, -22.0)])
         .cskHole(5.0, 10.0, 90)
         .rotate((0, 0, 0), (1, 0, 0), -90))

result = plate.union(hook)