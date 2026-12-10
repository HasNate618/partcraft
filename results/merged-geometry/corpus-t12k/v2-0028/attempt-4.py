import cadquery as cq
from math import pi

# ---------------- parameters (mm) ----------------
PLATE_L = 70.0          # plate length (X)
PLATE_W = 40.0          # plate width  (Y)
PLATE_T = 3.0           # plate thickness
HOLE_D  = 4.0           # screw hole diameter
HOLE_CC = 50.0          # screw hole spacing along length

ARM_W   = 25.0          # cradle / arm width (Y)
ARM_T   = 6.0           # arm thickness
ARM_LEN = 60.0          # developed (centreline) length of hook arm
BEND_R  = 15.0          # centreline radius of the 180 deg bend

STEM = ARM_LEN - pi * BEND_R        # straight run hanging below the plate
ZC   = -PLATE_T - STEM              # z of bend centre

# ---------------- mounting plate (top face z=0 = desk side) --------------
plate = (cq.Workplane("XY")
         .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
         .edges("|Z").fillet(5.0)
         .translate((0, 0, -PLATE_T)))

# ---------------- straight stem hanging down from plate ----------------
stem = (cq.Workplane("XY")
        .box(ARM_T, ARM_W, STEM, centered=(True, True, False))
        .translate((0, 0, ZC)))

# ---------------- 180 deg bend: half annulus, extruded across ARM_W ----
outer = (cq.Workplane("XZ").center(BEND_R, ZC)
         .circle(BEND_R + ARM_T / 2).extrude(ARM_W / 2, both=True))
inner = (cq.Workplane("XZ").center(BEND_R, ZC)
         .circle(BEND_R - ARM_T / 2).extrude(ARM_W / 2, both=True))
ring = outer.cut(inner)

cutter = (cq.Workplane("XY")
          .box(400, 220, 400, centered=(True, True, False))
          .translate((0, 0, ZC - 400)))
bend = ring.intersect(cutter)

# ---------------- fuse ------------------------------------------------
hook = plate.union(stem).union(bend)

# --------------- stress relief fillet where stem meets plate ----------
hook = (hook
        .edges(cq.selectors.BoxSelector((-ARM_T - 1, -ARM_W / 2 - 1, -PLATE_T - 1.0),
                                        (ARM_T + 1, ARM_W / 2 + 1, -PLATE_T + 1.0)))
        .fillet(2.5))

# ---------------- soften the free tip of the hook ---------------------
hook = (hook
        .edges(cq.selectors.BoxSelector((2 * BEND_R - ARM_T / 2 - 1.0, -ARM_W / 2 - 1.0, ZC - 1.5),
                                        (2 * BEND_R + ARM_T / 2 + 1.0, ARM_W / 2 + 1.0, ZC + 1.5)))
        .fillet(1.5))

# ---------------- screw holes ----------------------------------------
holes = (cq.Workplane("XY")
         .pushPoints([(HOLE_CC / 2, 0.0), (-HOLE_CC / 2, 0.0)])
         .circle(HOLE_D / 2)
         .extrude(PLATE_T + 6, both=True))

result = hook.cut(holes).clean()