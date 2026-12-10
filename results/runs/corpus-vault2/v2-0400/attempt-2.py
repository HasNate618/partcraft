import cadquery as cq
import math

# ---------- parameters (mm) ----------
W       = 130.0   # width across (X)
D       = 100.0   # base depth (Y)
BASE_T  = 12.0    # base plate thickness
LEAN    = 25.0    # tablet lean back from vertical (deg)
GAP     = 14.0    # slot gap (tablet + slim case)
PLATE_T = 16.0    # back support thickness (measured perpendicular)
TOP_Z   = 95.0    # height of back support front face
LIP_Z   = 24.0    # top of front retaining lip
PY, PZ  = 25.0, 5.0    # seat / back-plane intersection point
FOOT_R  = 7.0
FOOT_D  = 2.5

th = math.radians(LEAN)
sn, cs, tn = math.sin(th), math.cos(th), math.tan(th)

# seat plane : z = PZ + tan*(y-PY)      (rises toward the front)
# back plane : z = PZ - cot*(y-PY)      (steep, tablet rests on it)
y0 = PY + GAP*cs                 # lip inner face at seat level
z0 = PZ + GAP*sn
y_lip_top = y0 - (LIP_Z - z0)*tn
y_tf = PY - (TOP_Z - PZ)*tn      # plate front face at its top
y_tb = y_tf - PLATE_T*cs         # plate top, rear edge
z_tb = TOP_Z - PLATE_T*sn
y_bb = y_tb - (BASE_T - z_tb)*tn # plate rear face meets base top

prof = [
    (-D/2, 0.0), (D/2, 0.0), (D/2, LIP_Z), (y_lip_top, LIP_Z),
    (y0, z0), (PY, PZ), (y_tf, TOP_Z), (y_tb, z_tb), (y_bb, BASE_T), (-D/2, BASE_T),
]

body = cq.Workplane("YZ").polyline(prof).close().extrude(W).translate((-W/2, 0, 0))

# soften the vertical corners (all vertical edges except those on the underside)
sol = body.val()
vert = [e for e in sol.Edges()
        if abs(e.tangentAt(0).x) > 0.99 and e.Center().z > 1.0]
sol = sol.fillet(5.0, vert)

# charging-cable channel through the middle of the lip and seat
sol = sol.cut(cq.Workplane("XY").box(16, 35, 30).translate((0, 42.5, 12.5)).val())

# non-slip foot recesses in the underside
for px, py in [(-46, -36), (46, -36), (-46, 36), (46, 36)]:
    sol = sol.cut(cq.Workplane("XY").circle(FOOT_R).extrude(FOOT_D).translate((px, py, -0.5)).val())

result = cq.Workplane("XY").newObject([sol])