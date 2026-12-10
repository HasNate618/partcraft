import cadquery as cq

# ---------------- parameters (mm) ----------------
W          = 60.0    # overall width  (Y)
TRAY_L     = 80.0    # tray length    (X)
TAB_L      = 20.0    # hanging tab depth behind back wall -> 80 + 20 = 100 overall
H          = 40.0    # overall height
WALL       = 3.0     # wall thickness
FLOOR_BACK = 4.0     # floor top surface at back (low / drain end)
FLOOR_FRONT= 10.0    # floor top surface at front (high end)  -> 4.3 deg slope
LIP        = 15.0    # front lip height above the floor
FRONT_TOP  = FLOOR_FRONT + LIP          # = 25
TAB_T      = 3.0     # hook plate thickness
HOOK_DROP  = 15.0    # how far the hook leg hangs down

def floor_z(x):
    return FLOOR_BACK + (FLOOR_FRONT - FLOOR_BACK) * x / TRAY_L

# ---------------- outer body: trapezoid side profile, extruded across width ----
outer = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0),
               (TRAY_L, 0.0),
               (TRAY_L, FRONT_TOP),
               (WALL, H),
               (0.0, H)])
    .close()
    .extrude(W / 2.0, both=True)
)

# ---------------- interior cavity (sloped floor, open top) --------------------
inner = (
    cq.Workplane("XZ")
    .polyline([(WALL, floor_z(WALL)),
               (TRAY_L - WALL, floor_z(TRAY_L - WALL)),
               (TRAY_L - WALL, H + 20.0),
               (WALL, H + 20.0)])
    .close()
    .extrude(W / 2.0 - WALL, both=True)
)

body = outer.cut(inner)

# ---------------- over-the-sink hook tab at the back ---------------------------
tab_plate = (
    cq.Workplane("XY")
    .box(TAB_L + WALL, W, TAB_T, centered=False)
    .translate((-TAB_L, -W / 2.0, H - TAB_T))
)
hook_leg = (
    cq.Workplane("XY")
    .box(WALL, W, TAB_T + HOOK_DROP, centered=False)
    .translate((-TAB_L, -W / 2.0, H - TAB_T - HOOK_DROP))
)
body = body.union(tab_plate).union(hook_leg)

# ---------------- six 5 mm drainage holes through the sloped floor ------------
hole_pts = [(10.0, -17.0), (10.0, 0.0), (10.0, 17.0),
            (30.0, -17.0), (30.0, 0.0), (30.0, 17.0)]

holes = (
    cq.Workplane("XY")
    .workplane(offset=-2.0)
    .pushPoints(hole_pts)
    .circle(2.5)          # 5 mm diameter
    .extrude(H + 4.0)
)

result = body.cut(holes)

# ---------------- sanity -------------------------------------------------------
solid = result.val()
print("solids:", len(result.solids().vals()))
print("volume mm^3:", round(solid.Volume(), 1))
bb = result.val().BoundingBox()
print("bbox:", bb.xlen, bb.ylen, bb.zlen)