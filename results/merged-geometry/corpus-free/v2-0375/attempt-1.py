import cadquery as cq

# ---------------------------------------------------------------
# Wall planter: 120 (X) x 60 (Y) x 90 (Z), 3 mm walls, open top,
# 6 mm drain hole in the base, 40 mm wide hanging hook on the back.
# ---------------------------------------------------------------
W, D, H = 120.0, 60.0, 90.0   # outer width, depth, height
T = 3.0                       # wall / base thickness
R = 8.0                       # outer vertical corner radius

# ---- outer shell -------------------------------------------------
body = (
    cq.Workplane("XY")
    .box(W, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

# ---- inner cavity (open top, 3 mm base, 3 mm side walls) ---------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=T)
    .box(W - 2 * T, D - 2 * T, H - T + 5.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
)

planter = body.cut(cavity)

# ---- 6 mm drainage hole in the base ------------------------------
planter = planter.cut(
    cq.Workplane("XY").workplane(offset=-1.0).circle(3.0).extrude(T + 2.0)
)

# ---- 40 mm wide mounting hook on the back face -------------------
# Back face of the body is at y = -30.  Hook profile (y, z):
#   arm  : y -45..-30, z 84..90   (top arm, 6 mm thick)
#   lip  : y -45..-39, z 58..90   (6 mm thick, hangs down)
#   gap  : y -39..-30  = 9 mm wide rail slot, 26 mm deep
hook_pts = [
    (-30.0, 84.0),
    (-39.0, 84.0),
    (-39.0, 58.0),
    (-45.0, 58.0),
    (-45.0, 90.0),
    (-30.0, 90.0),
]

hook = (
    cq.Workplane("YZ", origin=(-20.0, 0.0, 0.0))
    .polyline(hook_pts)
    .close()
    .extrude(40.0)
)

planter = planter.union(hook)

result = planter