import cadquery as cq
import math

# ---- design parameters -------------------------------------------
W        = 300.0   # overall width  (Y)
D        = 210.0   # overall depth  (X)
H        = 70.0    # overall height at the back (Z)
T_PLAT   = 5.0     # platform thickness (perpendicular to the incline)
RAIL_T   = 3.0     # side rail thickness
RAIL_H   = 20.0    # side rail height above the platform surface
LIP_T    = 3.0     # front lip thickness
LIP_H    = 8.0     # front lip height above the platform surface
R_FIL    = 1.0     # edge round

# ---- incline angle ------------------------------------------------
# Platform underside touches the desk at the front edge; the platform top
# surface reaches (H - RAIL_H) at the back so the side rails top out at H.
def _f(th):
    return (H - RAIL_H) - T_PLAT / math.cos(th) - D * math.tan(th)

lo, hi = 1e-6, math.radians(45.0)
for _ in range(100):
    mid = 0.5 * (lo + hi)
    if _f(mid) > 0.0:
        lo = mid
    else:
        hi = mid
theta = 0.5 * (lo + hi)
tan_t, cos_t = math.tan(theta), math.cos(theta)

z0       = T_PLAT / cos_t        # platform top surface at x = 0
z_top_bk = H - RAIL_H            # platform top surface at x = D (50 mm)
z_und_bk = z_top_bk - z0         # platform underside at x = D

# ---- inclined top platform (5 mm thick) ---------------------------
platform = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (0.0, z0), (D, z_top_bk), (D, z_und_bk)])
    .close()
    .extrude(W / 2.0, both=True)
)

# ---- front lip (8 mm above the platform surface) ------------------
lip = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (0.0, z0 + LIP_H), (LIP_T, z0 + LIP_H), (LIP_T, LIP_T * tan_t)])
    .close()
    .extrude(W / 2.0, both=True)
    .faces(">Z").edges().fillet(R_FIL)
)

# ---- side rails (3 mm thick, 20 mm above platform, down to desk) --
rail = (
    cq.Workplane("XZ")
    .polyline([(0.0, 0.0), (0.0, z0 + RAIL_H), (D, z_top_bk + RAIL_H), (D, 0.0)])
    .close()
    .extrude(RAIL_T / 2.0, both=True)
    .faces(">Z").edges().fillet(R_FIL)
    .translate((0.0, W / 2.0 - RAIL_T / 2.0, 0.0))
)

result = platform.union(lip).union(rail).union(rail.mirror("XZ"))