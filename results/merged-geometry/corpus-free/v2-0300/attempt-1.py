import cadquery as cq

# --- parameters (mm) -------------------------------------------------------
L, W, H = 320.0, 220.0, 20.0   # outer size of tray under a 4-slice toaster
WALL = 3.0                      # wall + floor thickness
CORNER = 22.0                   # outer corner radius
RIM_R = 1.0                     # soft edge on the top rim
FOOT_D, FOOT_H = 12.0, 2.0      # little feet so air can flow / no rocking

# --- open box body ---------------------------------------------------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(CORNER)
)

tray = body.faces(">Z").shell(-WALL)

# soften the rim (outer and inner top edges)
tray = tray.edges(">Z").fillet(RIM_R)

# --- feet ------------------------------------------------------------------
fx = L / 2 - 28.0
fy = W / 2 - 28.0
feet = (
    cq.Workplane("XY")
    .workplane(offset=-FOOT_H)
    .pushPoints([(fx, fy), (-fx, fy), (-fx, -fy), (fx, -fy)])
    .circle(FOOT_D / 2)
    .extrude(FOOT_H + 0.6)          # small overlap into the floor
)

result = tray.union(feet)