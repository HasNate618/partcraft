import cadquery as cq

# ---- parameters (mm) ----
A, B = 55.0, 37.5          # outer oval semi-axes  -> 110 x 75 footprint
TA, TB = 52.0, 34.5        # inner cavity semi-axes (3 mm walls all round)
H = 20.0                   # overall height
Z_BOT = 4.0                # underside of dish body = top of the 4 mm feet
FLOOR_LOW = 7.0            # floor top at low (-X) end -> 3 mm thick there
FLOOR_HIGH = 12.0          # floor top at high (+X) end
SLOPE = (FLOOR_HIGH - FLOOR_LOW) / (2.0 * A)   # 5 mm fall over 110 mm

def zfloor(x):
    return FLOOR_LOW + SLOPE * (x + A)

# ---- dish body ----
body = (
    cq.Workplane("XY").workplane(offset=Z_BOT)
    .ellipse(A, B).extrude(H - Z_BOT)
)

# ---- four raised feet: 4 mm proud, merged into the body ----
foot_pts = [(35, 23), (-35, 23), (35, -23), (-35, -23)]
feet = (
    cq.Workplane("XY").workplane(offset=0.0)
    .pushPoints(foot_pts).circle(5.0).extrude(5.0)
)
body = body.union(feet)

# ---- hollow the inside, leaving a floor sloping 5 mm to the -X end ----
inner = (
    cq.Workplane("XY").workplane(offset=-1.0)
    .ellipse(TA, TB).extrude(27.0)
)
above_plane = (
    cq.Workplane("XZ")
    .polyline([(-60.0, zfloor(-60.0)), (60.0, zfloor(60.0)),
               (60.0, 30.0), (-60.0, 30.0)])
    .close().extrude(40.0, both=True)
)
cavity = inner.intersect(above_plane)
result = body.cut(cavity)

# ---- six 5 mm wide drainage slots along the low edge ----
slot_ys = [-15.0, -9.0, -3.0, 3.0, 9.0, 15.0]
cx = -34.0
rect_pts = [(cx, y) for y in slot_ys]
circ_pts = [(cx - 3.5, y) for y in slot_ys] + [(cx + 3.5, y) for y in slot_ys]

slots = (
    cq.Workplane("XY").workplane(offset=Z_BOT)
    .pushPoints(rect_pts).rect(7.0, 5.0).extrude(12.0)
).union(
    cq.Workplane("XY").workplane(offset=Z_BOT)
    .pushPoints(circ_pts).circle(2.5).extrude(12.0)
)
result = result.cut(slots)

result = result.clean()