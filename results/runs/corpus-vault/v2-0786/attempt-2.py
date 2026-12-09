import cadquery as cq
from cadquery import Vector, Solid

# =====================================================================
# Wall-mounted rope guide ("fairlead") that keeps a rope running
# straight along a wall.
#
# Model axes = MOUNTED orientation:
#   X = along the rope (horizontal, along the wall)
#   Y = away from the wall  (wall face = plane Y=0)
#   Z = up along the wall
# The same axes are the PRINT orientation: the part is printed standing
# with the plate's bottom edge, the arm and the cradle base on the bed
# (print direction +Z) -> no supports needed.
# =====================================================================

# ---------------- plate (screws to the wall) ----------------
PLATE_W, PLATE_T, PLATE_H = 42.0, 5.0, 22.0   # width, thickness, height
PLATE_R  = 5.0                                 # corner radius
HOLE_D, CSK_D = 4.4, 9.0                       # M4 clearance + 90deg csk
HOLE_X, HOLE_Z = 14.0, 11.0                    # screw spacing / height

# ---------------- arm (stand-off) ----------------
ARM_W, ARM_T = 11.0, 7.0
ARM_Y0, ARM_Y1 = 5.0, 16.0

# ---------------- cradle pedestal ----------------
PED_W = 11.0
PED_Y0, PED_Y1 = 14.0, 34.0
PED_H = 18.0
TRO_Y, TRO_Z, TRO_R = 24.0, 12.0, 6.5          # rope channel axis / radius

# ================= plate =================
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False)))
plate = plate.edges("|Y").fillet(PLATE_R)

# countersunk screw holes (cut with explicit solids for determinism)
csk_depth = (CSK_D - HOLE_D) / 2.0
for x in (-HOLE_X, HOLE_X):
    plate = plate.cut(Solid.makeCylinder(HOLE_D / 2.0, PLATE_T + 2.0,
                                         Vector(x, -1.0, HOLE_Z), Vector(0, 1, 0)))
    plate = plate.cut(Solid.makeCone(CSK_D / 2.0, HOLE_D / 2.0, csk_depth,
                                     Vector(x, PLATE_T, HOLE_Z), Vector(0, -1, 0)))

# ================= arm =================
arm = (cq.Workplane("XY")
       .box(ARM_W, ARM_Y1 - ARM_Y0, ARM_T, centered=(True, False, False))
       .translate((0, ARM_Y0, 0)))

# ================= cradle pedestal =================
ped = (cq.Workplane("XY")
       .box(PED_W, PED_Y1 - PED_Y0, PED_H, centered=(True, False, False))
       .translate((0, PED_Y0, 0)))
# round the four vertical corners
ped = ped.edges("|Z").fillet(2.5)

# rope channel: half-round floor + straight vertical walls
cyl  = Solid.makeCylinder(TRO_R, PED_Y1 - PED_Y0 + 20.0,
                          Vector(-(PED_Y1 - PED_Y0 + 20.0) / 2.0, TRO_Y, TRO_Z),
                          Vector(1, 0, 0))
slot = (cq.Workplane("XY")
        .box(PED_W + 10.0, 2.0 * TRO_R, PED_H,
             centered=(True, False, False))
        .translate((0, TRO_Y - TRO_R, TRO_Z)))
ped = ped.cut(cyl).cut(slot)

# round the outer top edges of the cradle
ped = (ped.edges("|X")
       .filter(lambda e: e.Center().z > PED_H - 0.1
                and (abs(e.Center().y - PED_Y0) < 0.01
                     or abs(e.Center().y - PED_Y1) < 0.01))
       .fillet(2.0))

# ================= assemble =================
result = plate.union(arm).union(ped)

# soften the arm-to-plate root (concave blend, still printable)
result = (result.edges()
          .filter(lambda e: abs(e.Center().y - ARM_Y0) < 0.01
                   and e.Center().z < ARM_T + 0.5
                   and abs(e.Center().x) < ARM_W / 2.0 + 0.5)
          .fillet(3.0))

# soften the channel rim so the rope is not chafed
result = (result.edges("|X")
          .filter(lambda e: abs(e.Center().z - PED_H) < 0.01
                   and abs(abs(e.Center().y - TRO_Y) - TRO_R) < 0.01)
          .fillet(0.8))

# sanity report (printed in the kernel log)
bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("rope axis offset from wall: %.1f mm, channel radius %.1f mm"
      % (TRO_Y, TRO_R))