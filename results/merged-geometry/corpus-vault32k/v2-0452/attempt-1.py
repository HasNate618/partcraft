import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
W       = 150.0    # overall width
D       = 90.0     # base depth
BASE_T  = 5.0      # base plate / wall thickness
LIP_T   = 6.0      # front lip thickness
LIP_H   = 10.0     # front lip height above base top
BACK_T  = 6.0      # backrest panel thickness
ANG     = 70.0     # backrest angle from horizontal
TOTAL_H = 130.0    # overall height
Y0      = 17.0     # backrest front face at base-top level
GUS_T   = 4.0      # visible side gusset thickness
GUS_TOP = 105.0    # height where the gusset rear leg stops
SLOT_W  = 5.0      # cable slot width
SLOT_L  = 25.0     # cable slot length
SLOT_X  = 35.0     # cable slot centre offset from mid-plane
SLOT_Y  = 55.0     # cable slot front edge

a     = math.radians(ANG)
slope = 1.0 / math.tan(a)                 # dY per dZ along the backrest
sin_a = math.sin(a)
tilt  = math.radians(90.0 - ANG)          # 20 deg lean back from vertical
ux, uy = math.sin(tilt), math.cos(tilt)   # up-slope unit vector
nx, ny = uy, -ux                          # front-face -> rear-face normal

def yf(z):   # backrest front face Y at height z
    return Y0 + (z - BASE_T) * slope

def yr(z):   # backrest rear face Y at height z
    return yf(z) + BACK_T / sin_a

# ---------------- base plate ----------------
base = cq.Workplane("XY").box(W, D, BASE_T, centered=(True, False, False))

# ---------------- front lip (10 mm high, rounded top) ----------------
lip = (cq.Workplane("XY")
       .box(W, LIP_T, BASE_T + LIP_H, centered=(True, False, False))
       .edges(">Z").fillet(2.0))

# ---------------- backrest, 70 deg, rounded top edge ----------------
r  = BACK_T / 2.0
cz = TOTAL_H - r
cy = yf(cz) + r / sin_a
p1 = (cy - r * nx, cz - r * ny)      # tangency point on front face
p2 = (cy + r * nx, cz + r * ny)      # tangency point on rear face
pm = (cy + r * ux, cz + r * uy)      # arc mid point (over the top)

back = (cq.Workplane("YZ")
        .moveTo(yf(0.0), 0.0)
        .lineTo(*p1)
        .threePointArc(pm, p2)
        .lineTo(yr(0.0), 0.0)
        .close()
        .extrude(W - 2.0 * GUS_T)
        .translate((-(W / 2.0 - GUS_T), 0, 0)))

# ---------------- side gussets (A-frame legs) ----------------
def gusset():
    return (cq.Workplane("YZ")
            .moveTo(yf(0.0), 0.0)
            .lineTo(yf(GUS_TOP), GUS_TOP)
            .lineTo(yr(GUS_TOP), GUS_TOP)
            .lineTo(D, 0.0)
            .close()
            .extrude(GUS_T + 1.0))          # 1 mm buried inside the backrest

gus_r = gusset().translate((W / 2.0 - GUS_T - 1.0, 0, 0))
gus_l = gusset().translate((-(W / 2.0), 0, 0))

# ---------------- two 5 mm cable slots through the base ----------------
slot = (cq.Workplane("XY")
        .box(SLOT_W, SLOT_L, BASE_T + 2.0, centered=(True, False, False))
        .translate((SLOT_X, SLOT_Y, -1.0)))
slot2 = slot.translate((-2.0 * SLOT_X, 0, 0))

result = (base.union(lip).union(back).union(gus_l).union(gus_r)
          .cut(slot).cut(slot2))

print("bbox:", result.val().BoundingBox())
print("solids:", len(result.solids().vals()))