import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
top_d, base_d = 200.0, 90.0     # rim / base diameters
height = 90.0                   # overall height
wall = 3.0                      # side wall thickness (normal)
floor_t = 4.0                   # floor thickness
rim_w = 12.0                    # flat rim band width (radial)
draft = 2.0                     # wall lean at the rim, deg from vertical

rt, rb, zt = top_d / 2.0, base_d / 2.0, height

# ---- outer side wall: single circular arc through the base edge and the rim,
#      tangent-perpendicular to the rim at exactly `draft` degrees from vertical
th = math.radians(draft)
R = ((rt - rb) ** 2 + zt ** 2) / (2.0 * ((rt - rb) * math.cos(th) - zt * math.sin(th)))
cx = rt - R * math.cos(th)
cz = zt + R * math.sin(th)
Ri = R - wall                    # inner wall = concentric offset (uniform 3 mm)

def r_out(z):
    return cx + math.sqrt(R * R - (z - cz) ** 2)

def r_in(z):
    return cx + math.sqrt(Ri * Ri - (z - cz) ** 2)

z_taper = 72.0                   # where the inner wall leaves the 3 mm offset to form the thick rim

# ---------------- outer solid of revolution ----------------
outer = (cq.Workplane("XZ")
         .moveTo(0, 0)
         .lineTo(rb, 0)
         .threePointArc((r_out(height / 2.0), height / 2.0), (rt, height))
         .lineTo(0, height)
         .close()
         .revolve(360, (0, 0, 0), (0, 0, 1)))

# ---------------- inner cavity ----------------
cav = (cq.Workplane("XZ")
       .moveTo(0, floor_t)
       .lineTo(r_in(floor_t), floor_t)
       .threePointArc((r_in(40.0), 40.0), (r_in(z_taper), z_taper))
       .lineTo(rt - rim_w, height)
       .lineTo(rt - rim_w, height + 5.0)
       .lineTo(0, height + 5.0)
       .close()
       .revolve(360, (0, 0, 0), (0, 0, 1)))

bowl = outer.cut(cav)
box = cq.selectors.BoxSelector((-rt - 1, -rt - 1, height - 0.2), (rt + 1, rt + 1, height + 1.0))
bowl = bowl.edges(box).fillet(1.5)
result = bowl