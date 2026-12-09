import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 140.0                 # overall width  (Y)
D       = 105.0                 # overall depth  (X, front -> back)
LIP_T   = 5.0                   # lip wall thickness
LIP_H   = 12.0                  # lip height above the table
SEAT_Z  = 3.0                   # height of the valley corner (tablet seat)
ANG     = 20.0                  # tablet lean angle from horizontal (typing angle)
BACK_H  = SEAT_Z + (D - LIP_T) * math.tan(math.radians(ANG))

# ---------------- wedge profile (XZ) ----------------
profile = [
    (0.0, 0.0),
    (0.0, LIP_H),
    (LIP_T, LIP_H),
    (LIP_T, SEAT_Z),
    (D, BACK_H),
    (D, 0.0),
]
body = cq.Workplane("XZ").polyline(profile).close().extrude(W / 2.0, both=True)

# ---------------- cable slot through the lip ----------------
slot = (
    cq.Workplane("XY")
    .box(LIP_T + 8.0, 16.0, LIP_H - SEAT_Z + 4.0, centered=False)
    .translate((-4.0, -8.0, SEAT_Z))
)
body = body.cut(slot)

# ---------------- rubber foot recesses in the base ----------------
foot_pts = [
    (15.0,  W / 2 - 15.0), (15.0, -(W / 2 - 15.0)),
    (D - 15.0,  W / 2 - 15.0), (D - 15.0, -(W / 2 - 15.0)),
]
pads = (
    cq.Workplane("XY")
    .pushPoints(foot_pts)
    .circle(6.0)
    .extrude(2.0)
    .translate((0, 0, -0.5))
)
body = body.cut(pads)

solid = body.val()


def ext(e):
    bb = e.BoundingBox()
    return (bb.xlen, bb.ylen, bb.zlen)


# ---------------- outer vertical corners ----------------
vert = [e for e in solid.Edges() if ext(e)[0] < 1e-6 and ext(e)[1] < 1e-6]
outer_v = [e for e in vert if abs(e.Center().x) < 1e-6 and abs(e.Center().y) > 20.0]
outer_v += [e for e in vert if abs(e.Center().x - D) < 1e-6]
solid = solid.fillet(4.0, outer_v)

# ---------------- back top edge ----------------
top_e = [e for e in solid.Edges()
         if abs(e.center().z - BACK_H) < 1e-6 and abs(e.center().x - D) < 1e-6 and ext(e)[1] > 1.0]
solid = solid.fillet(3.0, top_e)

# ---------------- lip top front edges ----------------
lip_e = [e for e in solid.Edges()
         if abs(e.center().z - LIP_H) < 1e-6 and abs(e.center().x) < 1e-6 and ext(e)[1] > 1.0]
solid = solid.fillet(1.5, lip_e)

# ---------------- small chamfer on the base ----------------
base_e = [e for e in solid.Edges() if abs(e.center().z) < 1e-6 and e.geomType() == "LINE"]
solid = solid.chamfer(1.0, base_e)

result = solid