import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 100.0   # stand width along X (phone lies across it)
TILT    = 22.0    # lean-back angle, degrees from vertical
PHONE_T = 12.0    # phone thickness allowance (with case)
PHONE_H = 75.0    # phone short side -> height on the stand in landscape
BASE_T  = 5.0     # base plate thickness
LIP_T   = 11.0    # front lip thickness
LIP_H   = 16.0    # front lip top height
WALL_T  = 8.0     # back rest plate thickness
WALL_H  = 77.0    # back rest top height
DEPTH   = 62.0    # base depth (Y)
CH      = 2.0     # chamfer on lip top edges

th = math.radians(TILT)
s, c = math.sin(th), math.cos(th)

# phone plane: passes through the phone's bottom-back corner, tilted TILT from vertical
yB = LIP_T + PHONE_T * c          # bottom-back corner y
zB = BASE_T
# back plate back face = phone plane offset by WALL_T along the outward normal (c, -s)
yb0, zb0 = yB + WALL_T * c, zB - WALL_T * s
yBackTop = yb0 + (WALL_H - zb0) * math.tan(th)      # back face at wall top
yFrontTop = yB + (WALL_H - zB) * math.tan(th)       # front face at wall top
yBackBase = yb0 + (BASE_T - zb0) * math.tan(th)     # back face where it meets base top

pts = [
    (0.0, 0.0),                 # front bottom
    (DEPTH, 0.0),               # rear bottom
    (DEPTH, BASE_T),            # rear top of base plate
    (yBackBase, BASE_T),        # forward along base top to the back plate
    (yBackTop, WALL_H),         # up the back plate (back face)
    (yFrontTop, WALL_H),        # across the plate top
    (yB, BASE_T),               # down the phone rest plane to the base
    (LIP_T, BASE_T),            # forward along the base top
    (LIP_T, LIP_H - CH),        # up the lip inner face
    (LIP_T - CH, LIP_H),        # chamfer
    (CH, LIP_H),                # across lip top
    (0.0, LIP_H - CH),          # chamfer
]

profile = cq.Workplane("YZ").polyline(pts).close()
result = profile.extrude(W)

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("volume mm^3", result.val().Volume())