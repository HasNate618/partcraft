import cadquery as cq
import math

# Vent deflector, millimetres.
# Frame: X = width, +Y = forward (away from wall), +Z = up.
# Backplate 200 wide x 4 thick x 70 tall; rear hook wraps over a register
# lip that is 25 mm deep (25 mm clear gap between plate back and hook leg).
# Blade: 3 mm thick, 195 mm wide, sweeps 70 mm forward, rises 35 mm,
# tip leaves at 20 deg above horizontal. Two 15 mm tall side fins.

W = 200.0          # backplate width
BP_T = 4.0         # backplate thickness
BP_H = 70.0        # backplate height
LIP = 25.0         # register lip depth = hook gap
ARM_T = 4.0        # hook arm / leg thickness
LEG_DROP = 30.0    # how far the hook leg reaches down

BLADE_T = 3.0
BLADE_W = 195.0
RUN = 70.0
RISE = 35.0
TIP_ANG = 20.0
FIN_H = 15.0
FIN_T = 3.0

# ---- backplate + hook over the register lip ----
back = cq.Workplane("XY").box(W, BP_T, BP_H, centered=(True, False, False))
# top arm: extends 25 mm (lip gap) + 4 mm behind the plate, at the top
arm = (cq.Workplane("XY")
       .box(W, LIP + ARM_T, ARM_T, centered=(True, False, False))
       .translate((0, -(LIP + ARM_T), BP_H - ARM_T)))
# rear leg: drops down to retain the lip
leg = (cq.Workplane("XY")
       .box(W, ARM_T, LEG_DROP, centered=(True, False, False))
       .translate((0, -(LIP + ARM_T), BP_H - LEG_DROP)))

# ---- curved blade ----
a0 = math.radians(40.0)   # steeper exit from the plate
a1 = math.radians(TIP_ANG)
y0, z0 = BP_T, 5.0        # blade root on the plate face
path = (cq.Workplane("YZ")
        .moveTo(y0, z0)
        .spline([(y0 + 15, z0 + 8), (y0 + 35, z0 + 18),
                 (y0 + 55, z0 + 28), (y0 + RUN, z0 + RISE)],
                tangents=((math.cos(a0), math.sin(a0)),
                          (math.cos(a1), math.sin(a1))),
                includeCurrent=True))

# profile plane at the path start, perpendicular to the start tangent
n0 = (0.0, math.cos(a0), math.sin(a0))
plane = cq.Plane(origin=(0, y0, z0), xDir=(1, 0, 0), normal=n0)

blade = cq.Workplane(plane).rect(BLADE_W, BLADE_T).sweep(path, isFrenet=True)

# ---- side fins: 15 mm above the blade surface, flush with blade ends ----
# local +Y of the plane points down-forward, so fins sit at negative local Y
fin_cx = BLADE_W / 2 - FIN_T / 2
fin_cy = -(FIN_H / 2) + BLADE_T / 2 - BLADE_T  # span local Y +1.5 .. -16.5
fin_cy = -7.5
fin_r = (cq.Workplane(plane).center(fin_cx, fin_cy)
         .rect(FIN_T, FIN_H + BLADE_T).sweep(path, isFrenet=True))
fin_l = (cq.Workplane(plane).center(-fin_cx, fin_cy)
         .rect(FIN_T, FIN_H + BLADE_T).sweep(path, isFrenet=True))

result = back.union(arm).union(leg).union(blade).union(fin_r).union(fin_l)