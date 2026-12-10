import cadquery as cq
import math

# ---------- parameters (mm) ----------
W       = 130.0   # overall width (base + back plate)
D       = 95.0    # base depth
T_BASE  = 4.0     # base plate thickness
T_PLATE = 3.0     # back plate thickness
T_RIB   = 4.0     # side rib thickness
LIP_H   = 6.0     # front lip height above base top
T_LIP   = 3.0     # front lip thickness
ANG     = 60.0    # back plate angle from horizontal
Y_IN    = 11.0    # back-plate inner face meets base top at y = Y_IN
L_PLATE = 158.0   # back plate length along the incline
RIB_UP  = 85.0    # rib length along the plate mid-line

s = math.sin(math.radians(ANG))
c = math.cos(math.radians(ANG))

# ---------- base ----------
base = (cq.Workplane("XY")
        .box(W, D, T_BASE, centered=(True, True, False))
        .translate((0.0, D / 2, 0.0)))

# ---------- front lip (6 mm above the base top) ----------
lip = (cq.Workplane("XY")
       .box(W, T_LIP, LIP_H, centered=(True, True, False))
       .translate((0.0, T_LIP / 2, T_BASE)))
lip = lip.edges(">Z").fillet(1.0)

# ---------- back plate, 60 deg, 3 mm thick ----------
A  = (Y_IN, T_BASE)                               # inner face at base top
C  = (Y_IN + L_PLATE * c, T_BASE + L_PLATE * s)   # inner face, top
Bp = (Y_IN + T_PLATE * s, T_BASE - T_PLATE * c)   # outer face, bottom (inside base)
Dp = (C[0] + T_PLATE * s, C[1] - T_PLATE * c)     # outer face, top

plate = (cq.Workplane("YZ", origin=(-W / 2, 0, 0))
         .polyline([A, C, Dp, Bp]).close()
         .extrude(W))
top_z = T_BASE + L_PLATE * s
class ZAbove(cq.selectors.Selector):
    """Select edges whose centre lies above a given Z."""

    def __init__(self, z):
        super().__init__()
        self.z = z

    def filter(self, objectList):
        return [o for o in objectList if o.Center().z > self.z]


plate = plate.edges(ZAbove(top_z - 3.0)).fillet(1.2)

# ---------- side ribs (4 mm, triangular gussets) ----------
mid_y = Y_IN + (T_PLATE / 2) * s
mid_z = T_BASE - (T_PLATE / 2) * c
t0 = (3.0 - mid_z) / s
P1 = (mid_y + t0 * c, 3.0)
P2 = (P1[0] + RIB_UP * c, P1[1] + RIB_UP * s)
P3 = (D - 1.0, 3.0)
rib_profile = [P1, P2, P3]

rib_r = (cq.Workplane("YZ", origin=(W / 2 - T_RIB, 0, 0))
         .polyline(rib_profile).close().extrude(T_RIB))
rib_l = (cq.Workplane("YZ", origin=(-W / 2, 0, 0))
         .polyline(rib_profile).close().extrude(T_RIB))

# ---------- assemble ----------
result = base.union(lip).union(plate).union(rib_r).union(rib_l).clean()

print("plate inner top:", C, " outer top:", Dp)
print("rib hypotenuse angle from vertical:",
      round(math.degrees(math.atan2(P2[1] - P3[1], P2[0] - P3[0])) - 90, 1))
print("solid valid:", result.val().isValid())