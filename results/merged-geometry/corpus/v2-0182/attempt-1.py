import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W = 80.0            # bracket width (along the door face)
GAP = 40.0          # internal gap (door is 38 -> 2 mm clearance)
T = 4.0             # wall thickness
LEG = 50.0          # overall bracket height (top plate + legs)
SCREW_D = 5.0       # thumbscrew hole dia
SCREW_Z = -16.0     # thumbscrew hole height

FRONT = GAP + T     # 44 = outer face of the front wall
HOOK_W = 6.0        # hook width (X)
HOOK_PITCH = 25.0   # hook centre-to-centre
REACH = 20.0        # forward projection of the hook
ARM_BOT = -34.0     # underside of hook arm
ARM_T = 6.0
ARM_TOP = ARM_BOT + ARM_T     # -28
TIP_TOP = ARM_TOP + 8.0       # -20  -> 8 mm upturned tip
BEND_Y = 55.0                 # where the arm starts to turn up
RI = 3.0                      # inner bend radius
RO = RI + ARM_T               # 9
BC_Z = ARM_TOP + RI           # -25 bend centre height
TIP_Y = BEND_Y + RO           # 64 = FRONT + 20
CH = 2.5                      # print-friendly underside chamfer

# ---------------- clamp bracket (inverted U) ----------------
u_prof = [(-T, 0.0), (FRONT, 0.0), (FRONT, -LEG), (GAP, -LEG),
          (GAP, -T), (0.0, -T), (0.0, -LEG), (-T, -LEG)]
bracket = cq.Workplane("YZ").polyline(u_prof).close().extrude(W / 2.0, both=True)

# ---------------- 5 mm thumbscrew hole through the front face ----------------
screw = (cq.Workplane("XZ", origin=(0, FRONT + 2.0, SCREW_Z))
         .circle(SCREW_D / 2.0).extrude(12.0))
bracket = bracket.cut(screw)

# ---------------- hook (profile in YZ, extruded in X) ----------------
a = math.radians(-45.0)
mid_o = (BEND_Y + RO * math.cos(a), BC_Z + RO * math.sin(a))
mid_i = (BEND_Y + RI * math.cos(a), BC_Z + RI * math.sin(a))

hook = (
    cq.Workplane("YZ")
    .moveTo(FRONT - 1.0, ARM_BOT)          # root sunk 1 mm into the wall
    .lineTo(BEND_Y, ARM_BOT)
    .threePointArc(mid_o, (TIP_Y, BC_Z))   # outer bend
    .lineTo(TIP_Y, TIP_TOP)                # outer face of the tip
    .lineTo(BEND_Y + RI, TIP_TOP)          # tip top
    .lineTo(BEND_Y + RI, BC_Z)             # inner face of the tip
    .threePointArc(mid_i, (BEND_Y, ARM_TOP))  # inner bend
    .lineTo(FRONT - 1.0, ARM_TOP)
    .close()
    .extrude(HOOK_W / 2.0, both=True)
)

# 45 deg chamfers on the two long underside edges so the cantilever prints clean
cham = (
    cq.Workplane("XZ", origin=(0, FRONT + 26.0, 0))
    .polyline([(-HOOK_W / 2.0, ARM_BOT), (-HOOK_W / 2.0, ARM_BOT + CH),
               (-HOOK_W / 2.0 + CH, ARM_BOT)]).close()
    .polyline([(HOOK_W / 2.0, ARM_BOT), (HOOK_W / 2.0 - CH, ARM_BOT),
               (HOOK_W / 2.0, ARM_BOT + CH)]).close()
    .extrude(40.0)
)
hook = hook.cut(cham)

h_l = hook.translate((-HOOK_PITCH / 2.0, 0, 0))
h_r = hook.translate((HOOK_PITCH / 2.0, 0, 0))

result = bracket.union(h_l).union(h_r).clean()

print("bbox:", result.val().BoundingBox())
print("solids:", len(result.solids().vals()))