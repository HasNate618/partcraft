import math
import cadquery as cq

R_HOOK = 25.0          # hook centreline radius
R_ROD = 3.0            # rod radius (6 mm section)
R_BALL = 6.0           # ball tip radius (12 mm dia)
C = cq.Vector(0.0, 48.0, 55.0)   # hook arc centre: plate face 6 + 70 reach - (25+3) rod

# ---------------- wall plate: 30 wide x 60 tall x 6 thick --------------
plate = cq.Workplane("XY").box(30, 6, 60).translate((0, 3, 30))
plate = plate.edges("|Y").fillet(3)                    # softened corners

for z in (10.0, 50.0):                                 # two 4 mm holes, 40 mm apart
    plate = plate.cut(cq.Workplane("XZ", origin=(0, 3, z)).circle(2).extrude(8, both=True))

# ---------------- straight arm projecting 70 mm forward ---------------
arm = cq.Workplane("XY").add(
    cq.Solid.makeCylinder(R_ROD, 47.0, cq.Vector(0, 1, 30), cq.Vector(0, 1, 0)))

part = plate.union(arm)

# ---------------- hook: 25 mm radius, 225 deg of arc ------------------
torus = cq.Solid.makeTorus(R_HOOK, R_ROD, C, cq.Vector(1, 0, 0))

def polar(deg, r=400.0):
    a = math.radians(deg)
    return (C.y + r * math.cos(a), C.z + r * math.sin(a))

wedge = (cq.Workplane("YZ")
         .moveTo(C.y, C.z).lineTo(*polar(135)).lineTo(*polar(270)).close()
         .extrude(80, both=True))

part = part.union(cq.Workplane("XY").add(torus).cut(wedge))

# ---------------- 12 mm ball tip --------------------------------------
a = math.radians(135)
tip = cq.Vector(0, C.y + R_HOOK * math.cos(a), C.z + R_HOOK * math.sin(a))
part = part.union(cq.Workplane("XY").add(cq.Solid.makeSphere(R_BALL, tip)))

# ---------------- 3 mm fillet where the arm meets the plate -----------
part = part.edges(cq.selectors.BoxSelector((-3.5, 5.4, 26.4), (3.5, 6.6, 33.6))).fillet(3)

result = part