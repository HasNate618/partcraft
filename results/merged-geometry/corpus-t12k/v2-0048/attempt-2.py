import cadquery as cq
from math import cos, sin, radians

# ---------------- parameters (mm) ----------------
PLATE_W = 80.0      # backplate width  (X)
PLATE_H = 120.0     # backplate height (Z)
PLATE_T = 5.0       # backplate thickness (Y)
ARM_W   = 40.0      # arm / cradle width (X)  -> 40 mm wide cradle
ARM_T   = 8.0       # arm thickness  (Z)
REACH   = 90.0      # projection of hook arm from plate front face (Y)
R_IN    = 25.0      # bend inner radius (hose seat)
R_OUT   = R_IN + ARM_T
HOLE_D  = 6.0
HOLE_SP = 80.0      # mounting hole spacing (vertical)

YC = PLATE_T + REACH - R_OUT      # bend centre Y  = 95 - 33 = 62
ZC = R_IN + ARM_T / 2.0           # bend centre Z  = 29 (arm centre line at Z=0)
SWEEP = 150.0                     # degrees of up-curve

# ---------------- backplate ----------------
plate = cq.Workplane("XY").box(PLATE_W, PLATE_T, PLATE_H).translate((0, PLATE_T / 2.0, 0))

# ---------------- arm + curved cradle as one extruded profile ----------------
a0 = radians(-90.0)               # start angle of bend (bottom, tangent to arm)
a1 = radians(-90.0 + SWEEP)       # end angle (tip of hook)
am_o = radians(-90.0 + SWEEP / 2.0)
am_i = radians(-90.0 + SWEEP / 2.0)

p_out_end = (YC + R_OUT * cos(a1), ZC + R_OUT * sin(a1))
p_in_end  = (YC + R_IN  * cos(a1), ZC + R_IN  * sin(a1))
p_out_mid = (YC + R_OUT * cos(am_o), ZC + R_OUT * sin(am_o))
p_in_mid  = (YC + R_IN  * cos(am_i), ZC + R_IN  * sin(am_i))

hook = (cq.Workplane("YZ")
        .moveTo(4.0, -ARM_T / 2.0)                       # 1 mm embedded in plate
        .lineTo(YC, -ARM_T / 2.0)                        # arm underside
        .threePointArc(p_out_mid, p_out_end)             # outer surface of bend
        .lineTo(p_in_end[0], p_in_end[1])                # tip end face
        .threePointArc(p_in_mid, (YC, ZC - R_IN))        # inner seat surface
        .lineTo(4.0, ARM_T / 2.0)                        # arm top surface
        .close()
        .extrude(ARM_W)
        .translate((-ARM_W / 2.0, 0, 0)))

result = plate.union(hook)

# ---------------- mounting holes ----------------
for z in (-HOLE_SP / 2.0, HOLE_SP / 2.0):
    result = result.cut(cq.Workplane("XZ").center(0, z).circle(HOLE_D / 2.0)
                        .extrude(20.0, both=True))

# ---------------- soften the arm-to-plate junction ----------------
try:
    result = result.edges(cq.selectors.BoxSelector((-21, -1, -5), (21, 6.5, 5))).fillet(3.0)
except Exception:
    pass

result = result.clean()