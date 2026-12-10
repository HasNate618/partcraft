import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 100.0   # stand width along X (phone lies across it)
TILT    = 22.0    # lean-back angle (degrees from vertical)
PHONE_T = 12.0    # phone thickness allowance (with case)
PHONE_H = 75.0    # phone short side -> height on the stand in landscape
BASE_T  = 5.0     # base plate thickness
LIP_T   = 10.0    # front lip thickness
LIP_H   = 14.0    # front lip top height
WALL_T  = 8.0     # back rest plate thickness
WALL_H  = 77.0    # back rest top height
DEPTH   = 62.0    # base depth (Y)
CH      = 2.0     # chamfer on lip top edges
GAP     = 1.0     # screen clearance between phone face and lip inner face

th = math.radians(TILT)
s, c, tn = math.sin(th), math.cos(th), math.tan(th)

# V-cradle: phone bottom edge sits on the ramp, back face on the plate
yB = LIP_T + PHONE_T * c + GAP       # phone bottom-back corner (V apex)
zB = BASE_T
yBackBase = yB + WALL_T * c + (BASE_T - (zB - WALL_T * s)) * tn   # plate back face @ base top
yBackTop  = yB + WALL_T * c + (WALL_H - (zB - WALL_T * s)) * tn   # plate back face @ plate top
yFrontTop = yB + (WALL_H - zB) * tn                               # plate front face @ plate top
zRampLip  = zB + (yB - LIP_T) * tn                                # ramp height at the lip face

pts = [
    (0.0, 0.0),                # front bottom
    (DEPTH, 0.0),              # rear bottom
    (DEPTH, BASE_T),           # rear top of base plate
    (yBackBase, BASE_T),       # forward along base top to back plate
    (yBackTop, WALL_H),        # up the back plate (outer face)
    (yFrontTop, WALL_H),       # across the plate top
    (yB, zB),                  # down the phone rest plane into the V apex
    (LIP_T, zRampLip),         # up the cradle ramp to the lip
    (LIP_T, LIP_H - CH),       # lip inner face
    (LIP_T - CH, LIP_H),       # chamfer
    (CH, LIP_H),               # lip top
    (0.0, LIP_H - CH),         # chamfer
]

result = cq.Workplane("YZ").polyline(pts).close().extrude(W)

# soften edges (3D fillets)
result = result.faces("<X").edges().fillet(2.5)                                             # side outlines
result = result.faces(">X").edges().fillet(2.5)
result = result.edges(cq.selectors.BoxSelector((-1, 45, 70), (W + 1, 70, 80))).fillet(3.0)   # plate top
result = result.edges(cq.selectors.BoxSelector((-1, -1, -1), (W + 1, 1, 1))).fillet(2.0)    # front bottom
result = result.edges(cq.selectors.BoxSelector((-1, 60, -1), (W + 1, 64, 1))).fillet(2.0)   # rear bottom

print("V apex y=%.2f  plate top front/back y=%.2f/%.2f" % (yB, yFrontTop, yBackTop))
print("volume cm3 = %.1f" % (result.val().Volume() / 1000.0))