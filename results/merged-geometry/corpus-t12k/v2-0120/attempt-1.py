import cadquery as cq
import math

# ---------------- dimensions (mm) ----------------
R_IN         = 71.0     # mouth inner radius (ID 142)
R_OUT        = 95.0     # rim outer radius   (OD 190)
Z_TOP        = 230.0    # top of rim
Z_RIM_BOT    = 196.0    # lowest point of rim
Z_KNEE       = 214.0    # where the under-cone meets the vertical wall
R_KNEE       = 75.0
GROOVE_Z0    = 220.0    # bag grip groove
GROOVE_Z1    = 226.0
GROOVE_FLOOR = 91.0     # 4 mm deep
LEG_TOP_Z    = 205.0
LEG_TOP_R    = 78.0
LEG_BOT_Z    = 8.0
LEG_BOT_R    = 96.0
FOOT_H       = 10.0

# ---------------- rim (revolved) ----------------
rim = (
    cq.Workplane("XZ")
    .moveTo(R_IN, Z_RIM_BOT)
    .lineTo(R_KNEE, Z_RIM_BOT)      # 4 mm flat bottom land
    .lineTo(R_OUT, Z_KNEE)          # self-supporting under-cone (~48 deg)
    .lineTo(R_OUT, Z_TOP)           # vertical outer wall
    .lineTo(R_IN, Z_TOP)            # flat top face
    .close()                        # inner wall
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# soften the top outer corner so the bag does not tear
rim = rim.edges(cq.selectors.NearestToPointSelector(cq.Vector(R_OUT, 0, Z_TOP))).fillet(3.0)

# ---------------- bag grip groove ----------------
groove = (
    cq.Workplane("XZ")
    .moveTo(GROOVE_FLOOR, GROOVE_Z0)
    .lineTo(R_OUT + 6, GROOVE_Z0)
    .lineTo(R_OUT + 6, GROOVE_Z1)
    .lineTo(GROOVE_FLOOR, GROOVE_Z1)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)
rim = rim.cut(groove)

# ---------------- grip ribs inside the groove (vertical, printable) ----------------
ribs = []
for i in range(6):
    a = math.radians(i * 60.0 + 15.0)
    p = cq.Vector(92.0 * math.cos(a), 92.0 * math.sin(a), GROOVE_Z0 - 1.0)
    ribs.append(cq.Solid.makeCylinder(1.6, (GROOVE_Z1 - GROOVE_Z0) + 2.0, p, cq.Vector(0, 0, 1)))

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

    wb = sect(LEG_BOT_R, 6.5, 10.5, LEG_BOT_Z)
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
solids = [rim.val()] + legs + feet + ribs
fused = solids[0].fuse(*solids[1:]).clean()
ss = fused.Solids()
result = ss[0] if len(ss) == 1 else fused