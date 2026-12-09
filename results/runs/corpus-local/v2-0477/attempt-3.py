import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, T = 100.0, 80.0, 8.0          # base width, depth, thickness
LIP_H, LIP_T = 12.0, 6.0            # front lip height above base top, thickness (wall)
BR_L, BR_T, BR_A = 110.0, 6.0, 55.0 # backrest length, thickness (wall), angle from base plane
SLOT_W = 20.0                       # cable/phone slot in front lip
NOTCH_W = 10.0                      # cable notch in backrest bottom
PAD_D, PAD_DEPTH = 12.0, 4.0        # rubber pad recess dia / depth

a = math.radians(BR_A)
c, s = math.cos(a), math.sin(a)
cot = c / s

# ---------------- base + front lip ----------------
base = cq.Workplane("XY").box(W, D, T, centered=(True, True, False))

lip = (cq.Workplane("XY")
       .box(W, LIP_T, T + LIP_H, centered=(True, True, False))
       .translate((0, -D / 2 + LIP_T / 2, 0)))

# ---------------- inclined backrest (extruded YZ profile) ----------------
yA, zA = -22.0, T                       # front face meets base top surface here
front_top = (yA + BR_L * c, zA + BR_L * s)
back_top = (front_top[0] + BR_T * s, front_top[1] - BR_T * c)
y_front_0 = yA - zA * cot               # front face carried down to z = 0
y_back_0 = yA + BR_T * s - zA * cot     # back face carried down to z = 0

pts = [(y_front_0, 0.0), (y_back_0, 0.0), back_top, front_top]
backrest = cq.Workplane("YZ").polyline(pts).close().extrude(W / 2.0, both=True)

part = base.union(lip).union(backrest)

# ---------------- 20 mm slot through the front lip ----------------
slot = cq.Workplane("XY").box(SLOT_W, LIP_T + 4.0, 14.0).translate(
    (0, -D / 2 + LIP_T / 2, T + 7.0))
part = part.cut(slot)

# ---------------- 10 mm cable notch in backrest bottom ----------------
notch = cq.Workplane("XY").box(NOTCH_W, 26.0, 14.0).translate((0, -17.5, T + 7.0))
part = part.cut(notch)

# ---------------- 4 mm rubber pad recesses under the base ----------------
pads = (cq.Workplane("XY")
        .pushPoints([(35, 28), (-35, 28), (35, -28), (-35, -28)])
        .circle(PAD_D / 2.0)
        .extrude(PAD_DEPTH + 1.0)
        .translate((0, 0, -1.0)))
part = part.cut(pads)

# ---------------- soften the backrest top ----------------
top_edges = part.edges(cq.selectors.BoxSelector(
    (-50.1, 40.5, 93.0), (50.1, 47.0, 99.0))).edges()
print("top edges:", len(top_edges))
part = part.fillet(1.5, top_edges)

result = part