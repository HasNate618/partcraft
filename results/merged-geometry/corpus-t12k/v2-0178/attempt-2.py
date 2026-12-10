import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, H = 85.0, 65.0, 70.0          # width (X), base depth (Y), overall height (Z)
FLOOR   = 4.0                        # base plate thickness
LIP_H   = 12.0                       # front lip height above the floor
LIP_T   = 5.0                        # front lip thickness
BACK_T  = 5.0                        # backrest thickness
ANG     = 60.0                       # backrest angle from horizontal (deg)
R       = 4.0                        # corner rounding
SLOT_W  = 10.0                       # charging cable slot width

tanA = math.tan(math.radians(ANG))
sinA = math.sin(math.radians(ANG))
cosA = math.cos(math.radians(ANG))

# back face of the backrest: from (yb0, 0) up to (D, H) at 60 deg
yb0 = D - H / tanA
# front face = back face offset BACK_T along (-sinA, cosA)
yf0 = yb0 - BACK_T * sinA - BACK_T * cosA / tanA
yft = yf0 + H / tanA

# ---------------- base plate + front lip ----------------
block = (cq.Workplane("XY")
         .box(W, D, FLOOR + LIP_H, centered=(True, False, False))
         .edges("|Z").fillet(R))                       # 4 mm plan corners

back_cut = (cq.Workplane("XY")
            .box(W + 6, D - LIP_T, LIP_H + 4, centered=(True, False, False))
            .translate((0, LIP_T, FLOOR)))              # keeps only a 5 mm front wall

base = block.cut(back_cut)

# ---------------- charging cable slot (through the base centre) ----------------
slot = (cq.Workplane("XY")
        .box(SLOT_W, 26.0, FLOOR + LIP_H + 6, centered=(True, False, False))
        .translate((0, -1.0, -3.0)))
base = base.cut(slot)

# ---------------- 60 degree backrest ----------------
backrest = (cq.Workplane("YZ")
            .polyline([(yf0, 0.0), (yft, H), (D, H), (yb0, 0.0)])
            .close()
            .extrude(W)
            .translate((-W / 2.0, 0.0, 0.0)))

result = base.union(backrest)

# ---------------- concave cradle junctions ----------------
interior = []
for e in result.edges().vals():
    try:
        t = e.tangentAt(0.5)
        c = e.Center()
    except Exception:
        continue
    if abs(t.x) > 0.99 and abs(c.z - FLOOR) < 0.01 and 3.0 < c.y < 30.0:
        interior.append(e)
if interior:
    try:
        result = result.fillet(2.5, interior)
    except Exception:
        pass

# ---------------- soften the exposed rims ----------------
cands = []
for e in result.edges().vals():
    try:
        t = e.tangentAt(0.5)
        c = e.Center()
    except Exception:
        continue
    if abs(t.x) > 0.99:
        if abs(c.z - H) < 0.01:                                        # top of backrest
            cands.append(e)
        elif abs(c.z - (FLOOR + LIP_H)) < 0.01:                        # top of lip
            cands.append(e)
if cands:
    try:
        result = result.fillet(1.8, cands)
    except Exception:
        pass