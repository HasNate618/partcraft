import math
import cadquery as cq

# ---------------- parameters (mm) ----------------
R_OUT   = 42.5          # rim outer radius  (85 mm OD)
R_IN    = 30.5          # rim inner radius  (12 mm radial rim width)
RIM_T   = 5.0           # rim axial thickness
SPOKE_W = 6.0           # spoke width  (tangential)
SPOKE_T = 6.0           # spoke thickness at hub
R_HUB   = 12.0          # hub radius (24 mm dia)
HUB_L   = 20.0          # hub length
BORE_R  = 11.1 / 2.0    # 11.1 mm bore
SCREW_R = 4.2 / 2.0     # M5 set screw -> 4.2 mm tapping hole
SCREW_Z = 14.0          # set screw height
F       = 1.5           # fillet radius
SPOKE_ANGLES = (90.0, 210.0, 330.0)

# ---------------- rim ----------------
rim = cq.Workplane("XY").circle(R_OUT).circle(R_IN).extrude(RIM_T).val()

# ---------------- hub ----------------
hub = cq.Workplane("XY").circle(R_HUB).extrude(HUB_L).val()

# ---------------- spokes ----------------
# 6 x 6 section at the hub, tapering to 6 x 5 where it enters the rim
def rect_wire(x, hw, z0, z1):
    pts = [(x, -hw, z0), (x, hw, z0), (x, hw, z1), (x, -hw, z1)]
    return cq.Wire.makePolygon([cq.Vector(*p) for p in pts])

loft = cq.Solid.makeLoft([rect_wire(8.0, SPOKE_W / 2, 0.0, SPOKE_T),
                          rect_wire(28.0, SPOKE_W / 2, 0.0, RIM_T)], ruled=True)
tail = cq.Solid.makeBox(8.0, SPOKE_W, RIM_T, cq.Vector(24.0, -SPOKE_W / 2, 0.0))
spoke = loft.fuse(tail)

part = rim.fuse(hub)
for ang in SPOKE_ANGLES:
    part = part.fuse(spoke.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))

# ---------------- raised index mark on the rim ----------------
part = part.fuse(cq.Solid.makeBox(6.0, 3.0, 3.0, cq.Vector(33.5, -1.5, RIM_T)))

# ---------------- bore + M5 set screw hole ----------------
part = part.cut(cq.Solid.makeCylinder(BORE_R, HUB_L + 2.0,
                                      cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1)))
part = part.cut(cq.Solid.makeCylinder(SCREW_R, 12.0,
                                      cq.Vector(4.0, 0, SCREW_Z), cq.Vector(1, 0, 0)))

# ---------------- fillets ----------------
# 1) concave vertical edges where spokes meet hub and rim
junc = []
for ang in SPOKE_ANGLES:
    a = math.radians(-ang)
    ca, sa = math.cos(a), math.sin(a)
    for e in part.edges("|Z").vals():
        c = e.Center()
        lx = c.x * ca - c.y * sa
        ly = c.x * sa + c.y * ca
        if abs(abs(ly) - SPOKE_W / 2) < 0.05 and (11.0 < lx < 12.7 or 30.0 < lx < 31.1):
            junc.append(e)
try:
    part = part.fillet(F, junc)
except Exception as ex:
    print("spoke fillet skipped:", ex)

# 2) rim outer edges
outer = [e for e in part.edges("%CIRCLE").vals()
         if abs(e.radius() - R_OUT) < 0.01]
try:
    part = part.fillet(F, outer)
except Exception as ex:
    print("rim fillet skipped:", ex)

# 3) hub top outer edge
hubtop = [e for e in part.edges("%CIRCLE").vals()
          if abs(e.radius() - R_HUB) < 0.01 and e.Center().z > HUB_L - 1.0]
try:
    part = part.fillet(F, hubtop)
except Exception as ex:
    print("hub fillet skipped:", ex)

sols = part.solids()
result = cq.Workplane(obj=sols[0] if len(sols) == 1 else part)