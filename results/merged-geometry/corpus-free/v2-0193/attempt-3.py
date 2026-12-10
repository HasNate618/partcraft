import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L, W, H = 120.0, 70.0, 90.0      # overall length (X), width/depth (Y), height (Z)
T = 3.0                          # wall thickness
FLOOR = 4.0                      # floor thickness
R = 15.0                         # curved-back corner radius (plan view)
WALL_H = 65.0                    # pocket wall / divider height
DIV_T = 5.0                      # divider thickness
Ri = R - T                       # matching inner radius -> uniform 3 mm wall

FRONT_Y = W / 2.0                # +35
BACK_Y = -W / 2.0                # -35
ARC_START = BACK_Y + R           # -20  (where rear corner rounding begins)
m = R / math.sqrt(2.0)           # arc mid-point offset  10.607
mi = Ri / math.sqrt(2.0)         # 8.485

# ---------------- outer plan silhouette: rounded (curved) back ----------------
outer_plan = (
    cq.Workplane("XY")
    .moveTo(-L / 2.0, ARC_START)
    .lineTo(-L / 2.0, FRONT_Y)
    .lineTo(L / 2.0, FRONT_Y)
    .lineTo(L / 2.0, ARC_START)
    .threePointArc((L / 2.0 - R + m, ARC_START - m), (L / 2.0 - R, BACK_Y))
    .lineTo(-(L / 2.0 - R), BACK_Y)
    .threePointArc((-(L / 2.0 - R + m), ARC_START - m), (-L / 2.0, ARC_START))
    .close()
)
outer_solid = outer_plan.extrude(WALL_H)

# ---------------- inner cavity: same centre, inner radius -> 3 mm walls ---------
inner_plan = (
    cq.Workplane("XY")
    .moveTo(-(L / 2.0 - T), ARC_START)
    .lineTo(-(L / 2.0 - T), FRONT_Y + 8.0)
    .lineTo(L / 2.0 - T, FRONT_Y + 8.0)
    .lineTo(L / 2.0 - T, ARC_START)
    .threePointArc((L / 2.0 - R + mi, ARC_START - mi), (L / 2.0 - R, BACK_Y + T))
    .lineTo(-(L / 2.0 - R), BACK_Y + T)
    .threePointArc((-(L / 2.0 - R + mi), ARC_START - mi), (-(L / 2.0 - T), ARC_START))
    .close()
)
cavity = inner_plan.extrude(WALL_H).translate((0, 0, FLOOR))

body = outer_solid.cut(cavity)          # floor 4 mm, walls 3 mm, open front + top

# ---------------- 5 mm vertical divider (splits front into two bays) ----------
divider = (
    cq.Workplane("XY")
    .box(DIV_T, (FRONT_Y + 32.0), WALL_H - FLOOR, centered=(False, False, False))
    .translate((-DIV_T / 2.0, BACK_Y + T, FLOOR))
)

# ---------------- 10 mm hanging loop ear on top of the back wall --------------
EAR_HW = 14.0            # half width  -> 28 mm wide ear
HOLE_Z = 78.0            # centre of the 10 mm hanging loop
RF = 4.0                 # top corner radius of the ear
ear_profile = (
    cq.Workplane("XZ", origin=(0, BACK_Y + T, 0))     # sketch in XZ, extrude -Y
    .moveTo(-EAR_HW, WALL_H - 2.0)
    .lineTo(-EAR_HW, H - RF)
    .threePointArc((-(EAR_HW - RF + RF / math.sqrt(2.0)), H - RF + RF / math.sqrt(2.0)),
                   (-(EAR_HW - RF), H))
    .lineTo(EAR_HW - RF, H)
    .threePointArc(((EAR_HW - RF + RF / math.sqrt(2.0)), H - RF + RF / math.sqrt(2.0)),
                   (EAR_HW, H - RF))
    .lineTo(EAR_HW, WALL_H - 2.0)
    .close()
)
ear = ear_profile.extrude(T)

loop_hole = (
    cq.Workplane("XZ", origin=(0, BACK_Y + 4.0, 0))
    .center(0, HOLE_Z)
    .circle(5.0)
    .extrude(8.0)
)

# ---------------- assemble ----------------
result = body.union(divider).union(ear).cut(loop_hole).clean()