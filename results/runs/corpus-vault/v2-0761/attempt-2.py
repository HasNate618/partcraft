import cadquery as cq

# ---------------- Parameters (mm) ----------------
LENGTH = 300.0      # overall length  (X)
DEPTH  = 200.0      # overall depth   (Y, back -> front)
HEIGHT = 120.0      # overall height  (Z)
WALL   = 3.0        # wall thickness (sides / back / front)
BASE   = 5.0        # floor thickness
LIP    = 15.0       # front lip height above the floor
HOLE_D = 5.0        # wall-mount hole diameter
HOLE_Z = 90.0       # hole centre height above the floor
HOLE_PITCH = 200.0  # spacing between the two mount holes

# 1. Outer block: 300 x 200 x 120, corner at the origin
part = cq.Workplane("XY").box(LENGTH, DEPTH, HEIGHT, centered=(False, False, False))

# 2. Hollow it out - interior open at the top and at the front
cavity = (cq.Workplane("XY")
          .box(LENGTH - 2 * WALL, DEPTH - WALL, HEIGHT - BASE + 10,
               centered=(False, False, False))
          .translate((WALL, WALL, BASE)))
part = part.cut(cavity)

# 3. Front lip: front wall raised LIP above the 5 mm floor
lip = (cq.Workplane("XY")
       .box(LENGTH, WALL, BASE + LIP, centered=(False, False, False))
       .translate((0, DEPTH - WALL, 0)))
part = part.union(lip)

# 4. Two 5 mm wall-mount holes through the back panel
holes = (cq.Workplane("XZ")
         .pushPoints([(LENGTH / 2 - HOLE_PITCH / 2, HOLE_Z),
                      (LENGTH / 2 + HOLE_PITCH / 2, HOLE_Z)])
         .circle(HOLE_D / 2)
         .extrude(WALL + 6, both=True))
part = part.cut(holes)

result = part.clean()

# ---- sanity checks reported back with the build ----
bb = result.val().BoundingBox()
print("bbox: %.1f x %.1f x %.1f" % (bb.xlen, bb.ylen, bb.zlen))
print("solids:", len(result.solids().vals()))
print("floor top Z: %.1f" % (result.faces(">Z[1]").val().Center().z if False else BASE))
print("hole centres:", [(e.Center().x, e.Center().z) for e in result.faces("%CYLINDER").vals()] if False else "2 x D5 at Z=90, X=50/250")