import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
PLATE_D   = 60.0      # backplate diameter
PLATE_T   = 5.0       # backplate thickness
ROD_D     = 8.0       # hook body diameter
BALL_D    = 20.0      # ball tip diameter
BEND_R    = 12.0      # centreline bend radius
Y_ARC     = 43.0      # start of the 90 deg bend
Y_RISER   = 55.0      # riser axis position (ball centre)
Z_RISER   = 12.0      # riser bottom
Z_TIP     = 22.0      # riser top / ball centre
SCREW_D   = 4.0       # screw holes
SCREW_POS = 18.0      # screw hole spacing (+/- Z)

# ---------------- backplate ----------------
plate = (cq.Workplane(obj=cq.Solid.makeCylinder(PLATE_D / 2.0, PLATE_T,
                                               cq.Vector(0, 0, 0),
                                               cq.Vector(0, 1, 0)))
         .edges().fillet(1.5))

# ---------------- hook arm path (Y-Z plane) ----------------
mid = (Y_ARC + BEND_R * cos(radians(-45.0)),
       Z_RISER + BEND_R * sin(radians(-45.0)))

path = (cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(Y_ARC, 0)
        .threePointArc(mid, (Y_RISER, Z_RISER))
        .lineTo(Y_RISER, Z_TIP))

hook = cq.Workplane("XZ").circle(ROD_D / 2.0).sweep(path, makeSolid=True)

# ---------------- ball tip ----------------
ball = cq.Workplane(obj=cq.Solid.makeSphere(BALL_D / 2.0,
                                            cq.Vector(0, Y_RISER, Z_TIP)))

# ---------------- root blend at the plate ----------------
blend = cq.Workplane(obj=cq.Solid.makeCone(7.0, ROD_D / 2.0, 6.0,
                                           cq.Vector(0, PLATE_T, 0),
                                           cq.Vector(0, 1, 0)))

# ---------------- assemble ----------------
part = cq.Workplane(obj=plate).union(hook).union(ball).union(blend)

# ---------------- screw holes ----------------
for dz in (SCREW_POS, -SCREW_POS):
    hole = cq.Workplane(obj=cq.Solid.makeCylinder(
        SCREW_D / 2.0, PLATE_T + 6.0,
        cq.Vector(0, -3.0, dz), cq.Vector(0, 1, 0)))
    part = part.cut(hole)

result = part