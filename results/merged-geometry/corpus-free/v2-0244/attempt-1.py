import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 320.0, 110.0, 90.0     # outer trough, open top
WALL      = 3.5                  # side wall thickness
BOTTOM    = 4.0                  # floor thickness
RIM_WALL  = 6.5                  # thicker top band
RIM_H     = 10.0                 # height of the thick top band
R_OUT     = 12.0                 # outer vertical corner radius
FOOT_R    = 7.0
FOOT_H    = 4.0                  # drain clearance under the box

# ---- main body (sits on feet, feet printed on the bed) ----
body = (
    cq.Workplane("XY")
    .workplane(offset=FOOT_H)
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT)
)

# ---- feet under the corners so runoff has somewhere to go ----
fx = L / 2 - 20.0
fy = W / 2 - 20.0
feet = (
    cq.Workplane("XY")
    .pushPoints([(-fx, -fy), (fx, -fy), (-fx, fy), (fx, fy)])
    .circle(FOOT_R)
    .extrude(FOOT_H)
)

# ---- main planting cavity ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FOOT_H + BOTTOM)
    .box(L - 2 * WALL, W - 2 * WALL, H, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT - WALL)
)

# ---- extra cut that leaves a thick rim band around the top ----
rim_cavity = (
    cq.Workplane("XY")
    .workplane(offset=FOOT_H + H - RIM_H)
    .box(L - 2 * RIM_WALL, W - 2 * RIM_WALL, RIM_H + 1.0, centered=(True, True, False))
    .edges("|Z").fillet(R_OUT - RIM_WALL)
)

# ---- drainage holes through the floor ----
dx = [-2.4, -1.2, 0.0, 1.2, 2.4]
drain = (
    cq.Workplane("XY")
    .workplane(offset=FOOT_H - 1.0)
    .pushPoints([(x * 50.0, 0.0) for x in dx])
    .circle(3.5)
    .extrude(BOTTOM + 2.0)
)

result = (
    body.union(feet)
        .cut(cavity)
        .cut(rim_cavity)
        .cut(drain)
)

# ---- soften the top edges ----
result = result.edges(">Z").chamfer(0.8)