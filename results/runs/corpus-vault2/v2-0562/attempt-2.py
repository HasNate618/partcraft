import cadquery as cq
import math

# ---------- dimensions (mm) ----------
W       = 380.0   # overall width  (X)
D       = 280.0   # overall depth  (Y)
H       = 100.0   # overall height at the rear (Z)
T_TOP   = 8.0     # top plate thickness
T_SIDE  = 5.0     # side wall thickness
T_FRONT = 5.0     # front wall thickness
T_REAR  = 5.0     # rear wall thickness
LIP     = 12.0    # front lip height above the desk
ANG     = 20.0    # tablet rest angle from horizontal
R_EDGE  = 3.0     # comfort fillet on the top edges

tanA   = math.tan(math.radians(ANG))
y_lip  = D - (H - LIP) / tanA          # start of the 20 deg rest plane (~38.2)
z_roof = (LIP - T_TOP) + (D - T_REAR - y_lip) * tanA

# outer wedge profile in the YZ plane (y = depth, z = height)
outer_pts = [(0.0, 0.0), (D, 0.0), (D, H), (y_lip, LIP), (0.0, LIP)]

# hollow cavity: 8 top / 5 front / 5 rear / 5 sides, open bottom
cav_pts = [(T_FRONT, 0.0), (D - T_REAR, 0.0),
           (D - T_REAR, z_roof), (y_lip, LIP - T_TOP), (T_FRONT, LIP - T_TOP)]

outer  = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)
cavity = (cq.Workplane("YZ").polyline(cav_pts).close()
          .extrude(W - 2.0 * T_SIDE).translate((T_SIDE, 0.0, 0.0)))

part = outer.cut(cavity).clean()

# soften the two long top edges (front lip edge and rear top edge)
top_edges = []
for e in part.edges("|X").vals():
    c = e.center()
    if (abs(c.y) < 1e-6 and abs(c.z - LIP) < 1e-6) or \
       (abs(c.y - D) < 1e-6 and abs(c.z - H) < 1e-6):
        top_edges.append(e)
part = part.newObject(top_edges).fillet(R_EDGE)

result = part.clean()