import cadquery as cq
import math

# ---------------- parameters ----------------
BASE_W, BASE_D, BASE_T = 170.0, 120.0, 6.0
CORNER_R = 12.0

CX = 48.0                     # cradle axis offset from centreline
R_IN, R_OUT = 30.0, 35.0      # cradle bore / outer (5 mm wall)
AXIS_Z = BASE_T + R_IN        # 36 : cradle floor flush with base top
ARM_TOP = BASE_T + 40.0       # 46 : 40 mm tall arms
ARM_BOT = 5.5                 # buried in base for a clean union
LIP = 8.0                     # retaining lip width (points inward)

ARM_Y0, ARM_Y1 = -55.0, 5.0
ARM_DEPTH = ARM_Y1 - ARM_Y0   # 60

REAR_T = 5.0
REAR_H = 20.0
NOTCH_W = 12.0

dz = ARM_TOP - AXIS_Z                                  # 10
lip_tip_x = CX - (math.sqrt(R_IN**2 - dz**2) + LIP)    # 11.716
lip_root_x = CX - 30.2                                 # buried in the wall


def place_y(shape, y0):
    bb = shape.val().BoundingBox()
    return shape.translate((0.0, y0 - bb.ymin, 0.0))


def make_arm(cx):
    # curved cradle shell: annulus, trimmed to height
    tube = (cq.Workplane("XZ").center(cx, AXIS_Z).circle(R_OUT).extrude(ARM_DEPTH)
            .cut(cq.Workplane("XZ").center(cx, AXIS_Z).circle(R_IN).extrude(ARM_DEPTH)))
    tube = place_y(tube, ARM_Y0)
    tube = tube.cut(cq.Workplane("XY").box(600, 600, 200).translate((0, 0, ARM_TOP + 100)))
    tube = tube.cut(cq.Workplane("XY").box(600, 600, 200).translate((0, 0, ARM_BOT - 100)))
    # 8 mm retaining lip, 45 deg lead-in ramp underneath
    lip = (cq.Workplane("XZ")
           .moveTo(cx - (math.sqrt(R_IN**2 - dz**2) + LIP), ARM_TOP)
           .lineTo(cx - 30.2, ARM_TOP)
           .lineTo(cx - 30.2, ARM_TOP - 5.0)
           .close()
           .extrude(ARM_DEPTH))
    lip = place_y(lip, ARM_Y0)
    return tube.union(lip)


arm_r = make_arm(CX)
arm_l = arm_r.mirror("YZ")

# ---------------- base ----------------
base = (cq.Workplane("XY").rect(BASE_W, BASE_D).extrude(BASE_T)
        .edges("|Z").fillet(CORNER_R))

# ---------------- rear wall (follows base outline) ----------------
outline = (cq.Workplane("XY").rect(BASE_W, BASE_D).extrude(BASE_T + REAR_H)
           .edges("|Z").fillet(CORNER_R))
wall = (cq.Workplane("XY").box(BASE_W, REAR_T, REAR_H)
        .translate((0, BASE_D / 2 - REAR_T / 2, BASE_T + REAR_H / 2)))
wall = wall.intersect(outline)

dock = base.union(wall).union(arm_r).union(arm_l)

# ---------------- 12 mm USB cable notch, rear centre ----------------
notch = (cq.Workplane("XY").box(NOTCH_W, 20, 60)
         .translate((0, BASE_D / 2 - 5, BASE_T / 2)))
dock = dock.cut(notch)
dock = dock.faces("<Z").edges().fillet(1.5)

result = dock