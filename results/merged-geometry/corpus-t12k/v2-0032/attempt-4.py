import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
plate_d   = 60.0     # backplate diameter
plate_t   = 4.0      # backplate thickness
arm_proj  = 90.0     # arm projection beyond plate face
arm_w     = 30.0     # arm / cup end width  (X)
arm_t     = 8.0      # arm thickness        (Z)
ri        = 10.0     # up-bend inner radius
ro        = ri + arm_t                      # 18  outer radius
lip_h     = 30.0     # height of the upturned cup end above the bend
hole_d    = 4.0      # clearance hole
cs_d      = 8.0      # countersink diameter (90 deg included)
hole_z    = 20.0     # hole positions, above/below the arm root

y_bend = plate_t + arm_proj - ro            # 76  : straight arm ends here
zc     = arm_t / 2.0 + ri                   # 14  : bend centre height
y_out  = y_bend + ro                        # 94  : outermost point
y_in   = y_bend + ri                        # 86  : inner face of cup end
z_top  = zc + lip_h                         # 40  : top of cup end

c45 = math.cos(math.radians(45.0))
s45 = math.sin(math.radians(45.0))

# ---------------- hook arm (side profile, extruded across X) ----------------
arm = (
    cq.Workplane("YZ", origin=(-arm_w / 2.0, 0, 0))
    .moveTo(plate_t, -arm_t / 2.0)                              # root, bottom
    .lineTo(y_bend, -arm_t / 2.0)                               # underside of arm
    .threePointArc(
        (y_bend + ro * c45, zc - ro * s45),                     # outer bend
        (y_out, zc),
    )
    .lineTo(y_out, z_top)                                       # outer face of cup end
    .lineTo(y_in, z_top)                                        # top rim (8 mm)
    .lineTo(y_in, zc)                                           # inner face of cup end
    .threePointArc(
        (y_bend + ri * c45, zc - ri * s45),                     # inner bend
        (y_bend, arm_t / 2.0),
    )
    .lineTo(plate_t, arm_t / 2.0)                               # top of arm at plate
    .close()
    .extrude(arm_w)
)

# ---------------- backplate ----------------
plate = cq.Solid.makeCylinder(plate_d / 2.0, plate_t, pnt=cq.Vector(0, 0, 0), dir=cq.Vector(0, 1, 0))

result = plate.fuse(arm.val()).clean()

# ---------------- two countersunk mounting holes ----------------
for z in (hole_z, -hole_z):
    thru = cq.Solid.makeCylinder(hole_d / 2.0, 12.0, pnt=cq.Vector(0, -3, z), dir=cq.Vector(0, 1, 0))
    cone = cq.Solid.makeCone(
        cs_d / 2.0, hole_d / 2.0, (cs_d - hole_d) / 2.0,
        pnt=cq.Vector(0, plate_t, z), dir=cq.Vector(0, -1, 0),
    )
    result = result.cut(thru).cut(cone)

# ---------------- shallow concave scoop in the cup-end rim ----------------
scoop = cq.Solid.makeCylinder(
    40.0, arm_w + 4.0,
    pnt=cq.Vector(-(arm_w + 4.0) / 2.0, (y_in + y_out) / 2.0, z_top + 36.0),
    dir=cq.Vector(1, 0, 0),
)
result = result.cut(scoop)

result = result.clean()