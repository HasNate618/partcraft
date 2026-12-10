import cadquery as cq
import math

# ---------------- parameters ----------------
HW = 9.0            # half width of the handlebar clamp along the bar (Y)
BORE_R = 11.25      # 22.2mm handlebar + clearance
COLLAR_R = 16.0     # clamp outer radius
TILT = 12.0         # cradle back-lean, degrees
OX, OZ = -8.0, 46.0 # cradle bottom-centre position

a = math.radians(TILT)
ca, sa = math.cos(a), math.sin(a)

def box(l, w, h, x, y, z):
    """axis aligned box with its min corner at (x,y,z)"""
    return cq.Workplane("XY").box(l, w, h, centered=False).translate((x, y, z))

# ---------------- handlebar clamp ----------------
collar = cq.Workplane("XZ").circle(COLLAR_R).extrude(HW, both=True)

ears = (cq.Workplane("XZ").center(15, 0).rect(22, 14)
        .extrude(HW, both=True).edges("|Y").fillet(3.0))

clamp = collar.union(ears)
clamp = clamp.cut(cq.Workplane("XZ").circle(BORE_R).extrude(HW + 4, both=True))
# clamping slit: opens the bore toward +X, splits the bolt ears
clamp = clamp.cut(cq.Workplane("XZ").center(18.5, 0).rect(17, 3.0)
                  .extrude(HW + 2, both=True))
# M4 clamp bolt hole (vertical, through both ears)
clamp = clamp.cut(cq.Workplane("XY").workplane(offset=-12)
                  .center(20, 0).circle(2.3).extrude(24))

# ---------------- riser post ----------------
post = (cq.Workplane("XZ")
        .polyline([(-15, 0), (-1, 0), (-4, 50), (-15, 50)]).close()
        .extrude(HW, both=True))

# ---------------- phone cradle (built flat, then tilted) ----------------
plate_back = box(6, 96, 125, -3, -48, 0)          # 96 x 125 x 6 back plate
lip = box(20, 96, 15, -17, -48, -15)              # bottom cup
tabL = box(14, 6, 28, -17, -48, 0)                # side grips (84mm gap)
tabR = box(14, 6, 28, -17, 42, 0)
slotL = box(12, 8, 12, -6, -40, 95)               # velcro strap slots
slotR = box(12, 8, 12, -6, 32, 95)

cradle = plate_back.union(lip).union(tabL).union(tabR)
cradle = cradle.cut(slotL).cut(slotR)
cradle = cradle.rotate((0, 0, 0), (0, 1, 0), TILT).translate((OX, 0, OZ))

# ---------------- gusset (loft) tying post to plate ----------------
def L2G(x, y, z):
    return (x * ca + z * sa + OX, y, -x * sa + z * ca + OZ)

ptsA = [(-15, -9, 45), (-4, -9, 45), (-4, 9, 45), (-15, 9, 45)]
ptsB = [L2G(*p) for p in [(-3, -42, 30), (3, -42, 30), (3, 42, 30), (-3, 42, 30)]]

wireA = cq.Wire.makePolygon([cq.Vector(*p) for p in ptsA])
wireB = cq.Wire.makePolygon([cq.Vector(*p) for p in ptsB])
flare = cq.Solid.makeLoft([wireA, wireB], ruled=True)

# ---------------- assemble ----------------
body = (clamp.union(post).union(cradle)
        .union(cq.Workplane("XY").newObject([flare])))

result = body.clean()
print("solids:", len(result.solids().vals()))
for i, s in enumerate(result.solids().vals()):
    print(i, s.BoundingBox().xmin, s.BoundingBox().xmax,
          s.BoundingBox().ymin, s.BoundingBox().ymax,
          s.BoundingBox().zmin, s.BoundingBox().zmax)