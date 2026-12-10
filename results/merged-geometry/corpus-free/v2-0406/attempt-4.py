import cadquery as cq
import math

# ---------------- parameters ----------------
HW = 9.0            # half width of the handlebar clamp along the bar (Y)
BORE_R = 11.25      # 22.2mm handlebar + clearance
COLLAR_R = 16.0     # clamp outer radius
TILT = 12.0         # cradle back-lean, degrees
OX, OZ = -8.0, 46.0 # cradle bottom-centre position (global X,Z)

a = math.radians(TILT)
ca, sa = math.cos(a), math.sin(a)

def box(l, w, h, x, y, z):
    """axis aligned box, min corner at (x,y,z)"""
    return cq.Workplane("XY").box(l, w, h, centered=False).translate((x, y, z))

# ---------------- 1. handlebar clamp ----------------
collar = cq.Workplane("XZ").circle(COLLAR_R).extrude(HW, both=True)

ears = (cq.Workplane("XZ").center(15, 0).rect(22, 14)
        .extrude(HW, both=True).edges("|Y").fillet(3.0))

clamp = collar.union(ears)
clamp = clamp.cut(cq.Workplane("XZ").circle(BORE_R).extrude(HW + 4, both=True))
# clamping slit: opens the bore toward +X and splits the bolt ears
clamp = clamp.cut(cq.Workplane("XZ").center(18.5, 0).rect(17, 3.0)
                  .extrude(HW + 2, both=True))
# M4 clamp bolt (vertical, through both ears)
clamp = clamp.cut(cq.Workplane("XY").workplane(offset=-12)
                  .center(20, 0).circle(2.3).extrude(24))

# ---------------- 2. riser post ----------------
post = (cq.Workplane("XZ")
        .polyline([(-15, 0), (-1, 0), (-4, 52), (-15, 52)]).close()
        .extrude(HW, both=True))

# ---------------- 3. phone cradle (built flat, then tilted back) ----------------
plate_back = (cq.Workplane("YZ").rect(96, 125).extrude(6)
              .translate((-3, 0, 62.5)).edges("|X").fillet(10))  # 96x125x6, R10 corners
lip = box(20, 96, 15, -17, -48, -15)          # bottom cup
notch = box(6, 20, 13, -18, -10, -16)         # charging-cable notch in cup front
tabL = box(16, 6, 28, -17, -48, 0)            # side grips (84 mm clear)
tabR = box(16, 6, 28, -17, 42, 0)
slotL = box(12, 8, 12, -6, -40, 95)           # velcro strap slots
slotR = box(12, 8, 12, -6, 32, 95)

# tapered neck / flange tying the plate to the post (local frame, YZ sketch)
flange = (cq.Workplane("YZ")
          .polyline([(-9, -30), (9, -30), (42, 45), (-42, 45)]).close()
          .extrude(9).translate((-3, 0, 0)))   # local X -3..6

cradle = plate_back.union(lip).union(tabL).union(tabR).union(flange)
cradle = cradle.cut(slotL).cut(slotR)
cradle = cradle.rotate((0, 0, 0), (0, 1, 0), TILT).translate((OX, 0, OZ))

# ---------------- 4. assemble ----------------
result = clamp.union(post).union(cradle).clean()