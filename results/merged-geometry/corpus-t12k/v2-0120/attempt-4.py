import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
R_TOP_IN   = 71.0    # mouth inner radius at top (ID 142)
R_KNEE_IN  = 82.0    # inner cone reaches here at rim bottom
Z_RIM_BOT  = 196.0   # lowest point of the rim
R_OUT      = 95.0    # rim OD radius (OD 190)
Z_KNEE     = 214.0   # under-cone meets outer wall
Z_TOP      = 230.0
GZ0, GZ1   = 219.0, 227.0   # grip groove vertical extent at the OD
GR         = 91.0           # groove floor radius (4 mm deep)

LEG_TOP_Z  = 214.0
LEG_TOP_R  = 85.5
LEG_BOT_Z  = 8.0
LEG_BOT_R  = 96.0
FOOT_H     = 10.0

# ---------------- rim (revolved, all downward faces >= 45 deg) ----------------
rim = (
    cq.Workplane("XZ")
    .moveTo(R_KNEE_IN, Z_RIM_BOT)          # bottom of the V throat
    .lineTo(R_OUT, Z_KNEE)                 # under-cone 54 deg
    .lineTo(R_OUT, Z_TOP - 3.0)            # outer wall
    .threePointArc((R_OUT - 0.879, Z_TOP - 0.879), (R_OUT - 3.0, Z_TOP))   # R3 round
    .lineTo(73.5, Z_TOP)                   # flat top face
    .lineTo(R_TOP_IN + 0.7, Z_TOP - 2.0)   # small chamfer on mouth edge
    .close()                               # inner cone 72 deg
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- hooked bag-grip groove ----------------
# ceiling slopes at 56 deg so it prints without support and pinches the bag
groove = (
    cq.Workplane("XZ")
    .moveTo(GR, GZ0)
    .lineTo(R_OUT + 6, GZ0)
    .lineTo(R_OUT + 6, GZ1)
    .lineTo(GR, GZ0 + 2.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)
rim = rim.cut(groove)

# ---------------- grip nubs on the groove floor ----------------
nubs = []
for i in range(6):
    a = math.radians(i * 60.0 + 15.0)
    p = cq.Vector(92.5 * math.cos(a), 92.5 * math.sin(a), GZ0 - 1.0)
    nubs.append(cq.Solid.makeCylinder(1.6, 2.0, p, cq.Vector(0, 0, 1)))

# ---------------- legs ----------------
def make_leg(a_deg):
    a = math.radians(a_deg)
    ca, sa = math.cos(a), math.sin(a)

    def sect(r_c, hr, ht, z):
        loc = [(-hr, -ht), (hr, -ht), (hr, ht), (-hr, ht)]
        return cq.Wire.makePolygon(
            [cq.Vector((r_c + dr) * ca - dt * sa,
                       (r_c + dr) * sa + dt * ca, z) for dr, dt in loc],
            close=True)

    wb = sect(LEG_BOT_R, 5.5, 10.5, LEG_BOT_Z)
    wt = sect(LEG_TOP_R, 6.5, 13.0, LEG_TOP_Z)
    return cq.Solid.makeLoft([wb, wt], ruled=True)

def make_foot(a_deg):
    a = math.radians(a_deg)
    f = (cq.Workplane("XY")
         .box(20.0, 30.0, FOOT_H, centered=(True, True, False))
         .edges("|Z").fillet(4.0)
         .rotate((0, 0, 0), (0, 0, 1), a_deg)
         .translate((LEG_BOT_R * math.cos(a), LEG_BOT_R * math.sin(a), 0.0)))
    return f.val()

legs, feet = [], []
for ang in (0.0, 120.0, 240.0):
    legs.append(make_leg(ang))
    feet.append(make_foot(ang))

# ---------------- fuse ----------------
solids = [rim.val()] + legs + feet + nubs
fused = solids[0].fuse(*solids[1:]).clean()
ss = fused.Solids()
body = ss[0] if len(ss) == 1 else fused
body = body.rotate((0, 0, 0), (1, 0, 0), 180.0)
bb = body.BoundingBox()
body = body.translate((0, 0, -bb.zmin))
result = body