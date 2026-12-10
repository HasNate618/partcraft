import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
SLOT_W, SLOT_D, LEG_T = 22.0, 28.0, 5.0      # sink-rim slot
BODY_HX, BODY_HY, BODY_TOP = 16.0, 19.0, 32.0
LEG_HY = 14.0
TROUGH_R, TILT = 12.0, 12.0                  # cradle bore radius, tilt toward basin
BUMPER_X = 10.0                              # trough stops here -> brush-head bumper
AXIS_Z0 = 30.0                               # trough axis height at x = 0


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


# ---- upper body (sits on the rim) ----
body = box(-BODY_HX, BODY_HX, -BODY_HY, BODY_HY, 0.0, BODY_TOP)
body = body.edges("|Z").fillet(6.0)
body = body.faces(">Z").edges().fillet(2.0)

# ---- two legs that straddle the sink rim ----
leg_out = box(-BODY_HX, -SLOT_W / 2.0, -LEG_HY, LEG_HY, -SLOT_D, 0.0).edges("|Z").fillet(1.5)
leg_in = box(SLOT_W / 2.0, BODY_HX, -LEG_HY, LEG_HY, -SLOT_D, 0.0).edges("|Z").fillet(1.5)

part = body.union(leg_out).union(leg_in)

# ---- tilted cradle trough (open top, ends at the bumper) ----
L = (BUMPER_X + 40.0) / math.cos(math.radians(TILT))
ZP = AXIS_Z0 + 40.0 * math.tan(math.radians(TILT))
trough = (cq.Workplane("YZ")
          .circle(TROUGH_R)
          .extrude(L)
          .rotate((0, 0, 0), (0, 1, 0), TILT)
          .translate((-40.0, 0.0, ZP)))

part = part.cut(trough)

# ---- drain slot: water pooled at the low end escapes into the basin ----
drain = box(6.0, 21.0, -3.5, 3.5, 13.5, 18.5)
part = part.cut(drain)

result = part