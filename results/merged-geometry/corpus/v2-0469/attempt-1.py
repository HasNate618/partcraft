import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, H = 60.0, 40.0, 80.0      # body: width (X), depth (Y), height (Z)
ANG      = 70.0                 # phone slot angle from horizontal (leans back)
SLOT_W   = 12.0                 # phone slot width (perpendicular to phone plane)
LIP_H    = 8.0                  # front lip height above the slot floor
FLOOR_Z  = 35.0                 # height of slot floor at its back edge
BACK_TOP = 5.0                  # back wall thickness at the top face
CLIP_W, CLIP_T, CLIP_D = 35.0, 4.0, 10.0   # vent vane clip slot
CLIP_Z   = 50.0
NOTCH_W  = 10.0                 # cable notch width

ca = math.cos(math.radians(ANG))     # slot-axis Y component
sa = math.sin(math.radians(ANG))     # slot-axis Z component

# point where the phone back-rest plane meets the slot floor plane
y_q = D/2.0 - BACK_TOP - (H - FLOOR_Z) * ca / sa
Q = (0.0, y_q, FLOOR_Z)

# rotate about X so local +z -> slot axis u=(0,ca,sa), local +y -> -n (backwards)
rot = -(90.0 - ANG)

def slot_box(dx, dy, dz, cy, cz):
    """Box built in the slot's local frame: y=0 back plane, y=-SLOT_W front plane,
       z=0 floor plane, z grows up along the slot axis."""
    return (cq.Workplane("XY").box(dx, dy, dz)
            .translate((0.0, cy, cz))
            .rotate((0, 0, 0), (1, 0, 0), rot)
            .translate(Q))

body = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))

# 12 mm wide phone channel, open at the top, floor near the bottom-front
phone_slot = slot_box(W + 4, SLOT_W, 200, -SLOT_W/2.0, 100.0)

# clear the material in front of the slot above the 8 mm lip
lip_relief = slot_box(W + 4, 200, 200, -112.0, LIP_H + 100.0)

# 10 mm cable notch straight down through the floor and out the bottom
cable_cut = slot_box(NOTCH_W, SLOT_W, 60, -SLOT_W/2.0, 3.0 - 30.0)

# rear clip slot for the vent vane
clip_cut = (cq.Workplane("XY").box(CLIP_W, CLIP_D, CLIP_T)
            .translate((0.0, D/2.0 - CLIP_D/2.0, CLIP_Z)))

result = body.cut(phone_slot).cut(lip_relief).cut(cable_cut).cut(clip_cut)