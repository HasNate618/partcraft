import cadquery as cq
import math

# ---------------- parameters ----------------
L = 68.0          # overall length  (X)
W = 32.0          # overall width   (Y)
H = 22.0          # height at the tall back end (X = 0)
T = 2.5           # tip thickness at X = L
R = 8.0           # plan-view corner radius
SLOPE = math.degrees(math.atan((H - T) / L))   # ramp angle

# ---------------- wedge body ----------------
profile = (
    cq.Workplane("XZ")
    .polyline([(0, 0), (0, H), (L, T), (L, 0)])
    .close()
)
wedge = profile.extrude(W / 2.0, both=True)

# rounded plan outline, intersected with the wedge (rounds all vertical edges + the tip)
plan = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H + 2.0)
    .edges("|Z")
    .fillet(R)
    .translate((L / 2.0, 0, -1.0))
)
body = wedge.intersect(plan)

# ---------------- grip recess in the underside (draft walls, printable) ------
def rrect_solid(w, h, r, z, th):
    return (
        cq.Workplane("XY", origin=(0, 0, z))
        .rect(w, h)
        .extrude(th)
        .edges("|Z")
        .fillet(r)
    )

p_open = rrect_solid(58.0, 22.0, 4.0, 0.0, 1.0).faces("<Z").val().outerWire()
p_top = rrect_solid(55.0, 19.0, 3.4, 1.2, 1.0).faces("<Z").val().outerWire()
pocket = cq.Solid.makeLoft([p_open, p_top])
body = body.cut(cq.Workplane(obj=pocket).translate((L / 2.0, 0, 0)))

# ---------------- grip grooves across the ramp ----------------
sine_dir = (-L, H - T)
ln = math.hypot(*sine_dir)
u = (sine_dir[0] / ln, sine_dir[1] / ln)          # up-slope unit vector (X,Z)
n = (-u[1], u[0])                                  # outward normal (X,Z) -> up/back
for s in (0.20, 0.35, 0.50, 0.65):
    px = L * (1.0 - s)
    pz = T + s * (H - T)
    cx = px - 0.05 * n[0]
    cz = pz - 0.05 * n[1]
    cutter = (
        cq.Workplane("XZ")
        .polyline([(-0.6, 0.9), (0.6, 0.9), (0.6, 0.0), (0.0, -0.6), (-0.6, 0.0)])
        .close()
        .extrude(W, both=True)
        .rotate((0, 0, 0), (0, 1, 0), SLOPE)
        .translate((cx, 0, cz))
    )
    body = body.cut(cutter)

# ---------------- lanyard / keyring hole through the sides ----------------
hole = (
    cq.Workplane("XZ")
    .center(12.0, 14.0)
    .circle(2.25)
    .extrude(W, both=True)
)
body = body.cut(hole)

# ---------------- small bottom chamfer for bed adhesion ----------------
try:
    body = body.faces("<Z").edges().chamfer(0.5)
except Exception:
    pass

result = body