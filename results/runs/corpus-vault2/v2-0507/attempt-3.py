import cadquery as cq

# ---------------- parameters (mm) ----------------
WIDTH      = 200.0   # overall width
DEPTH      = 220.0   # overall depth (front -> back)
RAIL_T     = 18.0    # thickness of each side rail
RAIL_CX    = 82.0    # rail centreline offset from centre
LIP_TOP    = 36.0    # front lip height (stops the laptop sliding)
LIP_DEPTH  = 14.0    # front lip thickness along Y
INC_Z0     = 22.0    # incline height where it leaves the lip
BACK_Z     = 102.0   # rail height at the back  -> ~21 deg tilt
BAR_D      = 16.0    # cross bar depth
BAR_H      = 16.0    # cross bar height
FOOT_R     = 6.0     # rubber foot recess radius
FOOT_DEPTH = 1.6     # rubber foot recess depth

PROFILE = [(0.0, 0.0), (0.0, LIP_TOP), (LIP_DEPTH, LIP_TOP),
           (LIP_DEPTH, INC_Z0), (DEPTH, BACK_Z), (DEPTH, 0.0)]

def rail(cx):
    """Wedge-shaped side rail, drawn on the YZ plane and extruded in X."""
    wp = cq.Workplane("YZ").moveTo(*PROFILE[0])
    for p in PROFILE[1:]:
        wp = wp.lineTo(*p)
    solid = wp.close().extrude(RAIL_T)
    return solid.translate((cx - RAIL_T / 2.0, 0, 0))

body = rail(RAIL_CX).union(rail(-RAIL_CX))

# front + rear cross bars: wide flat footprint, keeps rails parallel
bar = cq.Workplane("XY").box(WIDTH, BAR_D, BAR_H, centered=(True, False, False))
body = body.union(bar).union(bar.translate((0, DEPTH - BAR_D, 0)))

# rear web: ties the two rails together at every layer (stiff + sliceable)
WEB_T = 12.0
WEB_Y = 202.0
slope = (BACK_Z - INC_Z0) / (DEPTH - LIP_DEPTH)
z_web = INC_Z0 + (WEB_Y - LIP_DEPTH) * slope
web_prof = [(WEB_Y, 0.0), (WEB_Y, z_web), (DEPTH, BACK_Z), (DEPTH, 0.0)]
wp = cq.Workplane("YZ").moveTo(*web_prof[0])
for p in web_prof[1:]:
    wp = wp.lineTo(*p)
web = wp.close().extrude(WEB_T).translate((-WEB_T / 2.0, 0, 0))
body = body.union(web)

# recesses for stick-on rubber feet
# for cx in (RAIL_CX, -RAIL_CX):
#     for y in (44.0, DEPTH - 44.0):
#         body = body.cut(
#             cq.Workplane("XY").center(cx, y).circle(FOOT_R).extrude(FOOT_DEPTH)
#         )

result = body