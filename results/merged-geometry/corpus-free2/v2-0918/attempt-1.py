import cadquery as cq

# ---------------- parameters (mm) ----------------
OD_R     = 25.0    # outside radius -> 50 mm outside diameter
GRV_R    = 21.0    # groove root radius -> 4 mm deep V groove
RIM_ID_R = 17.0    # rim inner radius (4 mm of rim under the groove root)
HALF_W   = 10.0    # 20 mm overall width

HUB_R    = 6.0     # 12 mm hub outside diameter
BORE_R   = 3.0     # 6 mm bore
HUB_HALF = 9.5     # hub length = 8 + 3 + 8 = 19 mm (8 mm each side of the web)
WEB_HALF = 1.5     # 3 mm web

GRV_HALF = 2.0     # groove is 4 mm wide at the outside diameter
R_CUT    = OD_R + 1.0

# ---------------- body without the groove ----------------
rim = cq.Workplane("XY").circle(OD_R).extrude(HALF_W, both=True)
rim = rim.cut(cq.Workplane("XY").circle(RIM_ID_R).extrude(HALF_W + 1, both=True))

hub = cq.Workplane("XY").cylinder(2 * HUB_HALF, HUB_R)
web = cq.Workplane("XY").cylinder(2 * WEB_HALF, RIM_ID_R + 1.0)

body = rim.union(hub).union(web)
body = body.cut(cq.Workplane("XY").cylinder(6 * HUB_HALF, BORE_R))

# ---------------- V groove cutter: disc minus two cones ----------------
slope  = GRV_HALF / (OD_R - GRV_R)          # axial run per unit radius (=0.5 -> 4 mm wide at OD)
z_apex = -GRV_R * slope                     # cone apex on the axis
z_top  = (R_CUT - GRV_R) * slope
h_cone = z_top - z_apex

disc    = cq.Workplane("XY").cylinder(2 * z_top, R_CUT)
cone_up = cq.Workplane(obj=cq.Solid.makeCone(
    0.0, R_CUT, h_cone, cq.Vector(0, 0, z_apex), cq.Vector(0, 0, 1)))
cone_dn = cq.Workplane(obj=cq.Solid.makeCone(
    0.0, R_CUT, h_cone, cq.Vector(0, 0, -z_apex), cq.Vector(0, 0, -1)))

groove = disc.cut(cone_up).cut(cone_dn)

result = body.cut(groove)