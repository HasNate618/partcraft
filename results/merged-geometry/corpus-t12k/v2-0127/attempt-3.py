import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_D   = 84.0
BASE_H   = 10.0
RIM_T    = 4.0
FLOOR_Z  = 4.0
R_FLOOR  = BASE_D / 2.0 - RIM_T     # 38
STEM_R   = 30.0                     # post radius at dish floor (dia 60)
COVE_H   = 5.0
TIP_R    = 22.5                     # post radius at top of taper
TAPER_Z  = 54.0
TOTAL_H  = 62.0

# ---------------- base + shallow dish ----------------
base = cq.Workplane("XY").circle(BASE_D / 2.0).extrude(BASE_H)

cutter = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_Z)
    .circle(R_FLOOR)
    .extrude(BASE_H + 2.0)
)
cutter = cutter.edges("<Z").fillet(3.0)

dish = base.cut(cutter)
dish = dish.edges(">Z").fillet(1.5)

# ---------------- radius profile of the post ----------------
pts = []
# cove out of the dish floor (tangent at both ends)
for i in range(1, 8):
    t = i / 7.0
    s = t * t * (3.0 - 2.0 * t)
    pts.append((STEM_R - 4.5 * s, FLOOR_Z + t * COVE_H))

R0 = STEM_R - 4.5
Z0 = FLOOR_Z + COVE_H
# gentle taper up the stem
for i in range(1, 13):
    t = i / 12.0
    pts.append((R0 + t * (TIP_R - R0), Z0 + t * (TAPER_Z - Z0)))

# rounded dome cap (quarter ellipse)
DOME_H = TOTAL_H - TAPER_Z
for i in range(1, 13):
    t = i / 12.0
    pts.append((TIP_R * math.sqrt(max(0.0, 1.0 - t * t)), TAPER_Z + t * DOME_H))

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(STEM_R + 1.0, 0.0)
    .lineTo(STEM_R, FLOOR_Z)
    .spline(pts, includeCurrent=True)
    .lineTo(0.0, 0.0)
    .close()
)
post = prof.revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))

result = dish.union(post)

# two finger scoops in the rim so loose ties/pins are easy to pinch out
for sgn in (1, -1):
    scoop = (
        cq.Workplane("YZ")
        .center(0, 0)
        .workplane(offset=-45.0)
        .circle(8.0)
        .extrude(90.0)
        .translate((0, sgn * (BASE_D / 2.0 - 1.0), 14.0 - 0.0))
    )
    scoop = (
        cq.Workplane("XZ")
        .workplane(offset=-sgn * (BASE_D / 2.0 - 1.0))
        .center(0, 14.0)
        .circle(8.0)
        .extrude(2.0 * sgn)
        .translate((0, sgn * (BASE_D / 2.0 - 1.0), 0))
        .translate((0, -sgn * (BASE_D / 2.0 - 1.0), 0))
    )
    result = result.cut(scoop)

# recess for a non-slip pad on the underside
pad = cq.Workplane("XY").workplane(offset=-0.01).circle(30.0).extrude(1.4)
result = result.cut(pad)

result = result.clean()