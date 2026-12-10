import cadquery as cq

# ---------------- parameters (mm) ----------------
N_KEYS   = 3          # key slots
SLOT     = 2.4        # clearance per key slot
T_OUT    = 3.5        # outer plate thickness
T_IN     = 1.8        # inner plate thickness
PLATE_W  = 26.0       # plate width  (X)
PLATE_L  = 64.0       # plate length (Y) -> covers a full key
PLATE_R  = 5.0        # plate corner radius
PIVOT_D  = 4.5        # M4 clearance hole
SPINE_T  = 5.0        # spine thickness (X)
SPINE_H  = 16.0       # spine height (Y)
Y_OFF    = 14.0       # plate front edge at Y = -Y_OFF

# ---------------- stack layout (pivot axis = Z) ----------------
thick = [T_OUT] + [T_IN] * (N_KEYS - 1) + [T_OUT]
stack = []
z = 0.0
for i, t in enumerate(thick):
    stack.append((z, z + t))
    z += t + SLOT
TOTAL = z - SLOT

# ---------------- plates ----------------
body = None
for (z0, z1) in stack:
    p = (cq.Workplane("XY", origin=(0, -Y_OFF, z0))
         .rect(PLATE_W, PLATE_L)
         .extrude(z1 - z0)
         .edges("|Z").fillet(PLATE_R))
    body = p if body is None else body.union(p)

# ---------------- spine (runs the full stack height) ----------------
spine = (cq.Workplane("XY", origin=(-PLATE_W / 2 - SPINE_T / 2, 0, 0))
         .rect(SPINE_T, SPINE_H)
         .extrude(TOTAL)
         .edges("|Z").fillet(2.0))
body = body.union(spine)

# ---------------- pivot bore ----------------
body = body.cut(cq.Workplane("XY").circle(PIVOT_D / 2).extrude(TOTAL))

# ---------------- countersink for M4 flat head (top face) ----------------
csk = cq.Workplane(obj=cq.Solid.makeCone(2.25, 4.2, 1.95, cq.Vector(0, 0, TOTAL - 1.95)))
body = body.cut(csk)

# ---------------- hex pocket for M4 nut (bottom face) ----------------
nut = cq.Workplane("XY").polygon(6, 2 * 7.4 / 3 ** 0.5).extrude(2.6)
body = body.cut(nut)

result = body.clean()

# ---------------- report ----------------
bb = result.val().BoundingBox()
print("bbox  X: %.2f..%.2f  Y: %.2f..%.2f  Z: %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
print("size  %.1f x %.1f x %.1f mm" % (bb.xlen, bb.ylen, bb.zlen))
print("volume %.1f mm^3   solids: %d" % (result.val().Volume(), len(result.solids().vals())))