import cadquery as cq
import math

# ============ Adjustable phone stand ============
# Base: 130 dia x 20 thick disc, underside pocket for a 60 mm steel washer
# Cradle arm: 110 mm long, 68 mm wide U-slot with 2 mm deep soft-liner recess
# Friction hinge: M5 pivot, 12 mm long pin, arc slot limits tilt 40-85 deg
# Rear prop leg: 90 mm long with three notches engaging base ridges

# ---- global parameters ----
BASE_D, BASE_T = 130.0, 20.0
WASHER_D, WASHER_DEPTH = 61.0, 5.0          # pocket for 60 mm washer, 0.5 clearance
PIV = (-20.0, 40.0)                          # hinge axis (x,z), axis along Y
PLATE_T, GAP_HALF = 6.0, 7.0                 # tower plates 6 thick, gap half-width 7
HUB_W, HUB_D = 12.0, 28.0                    # arm hub 12 wide (12 mm pivot zone)
PIN_D, PIN_L = 5.0, 12.0                     # M5 pivot pin, 12 mm long
STOP_R, STOP_D = 9.0, 4.0                    # tilt-stop pin radius / diameter
SLOT_W = 4.6                                 # arc slot width
TILT = 65.0                                  # modelled tilt (range 40-85)
ARM_L, ARM_W, ARM_TH = 110.0, 12.0, 18.0     # cradle arm length / width / thickness
HEAD_W, HEAD_U, HEAD_V = 84.0, 20.0, 36.0    # cradle head block
USLOT_W, USLOT_V, LINER = 68.0, 12.0, 2.0    # U-slot width, depth, liner recess
LEG_L, LEG_W, LEG_TH = 90.0, 20.0, 8.0       # rear prop leg
FOOT = (-42.0, 20.0)                         # leg foot on base top surface

th = math.radians(TILT)
ux, uz = math.cos(th), math.sin(th)          # arm direction
vx, vz = -uz, ux                             # arm normal (front face direction)

def P(d, e=0.0):
    """point on arm axis at distance d from pivot, offset e along normal"""
    return (PIV[0] + d*ux + e*vx, PIV[1] + d*uz + e*vz)

# ---- base disc with washer pocket (underside) and finger scallop ----
base = cq.Workplane("XY").circle(BASE_D/2).extrude(BASE_T)
base = base.faces("<Z").workplane().circle(WASHER_D/2).cutBlind(-WASHER_DEPTH)
base = base.faces("<Z").workplane(centerOption="ProjectedOrigin").center(0, -WASHER_D/2) \
           .circle(6.0).cutBlind(-WASHER_DEPTH)

# ---- hinge tower: two plates with rounded tops, M5 holes, arc slots ----
for s in (1, -1):
    y_in = s*GAP_HALF                    # inner face of plate (+/-7)
    y_out = s*(GAP_HALF + PLATE_T)       # outer face of plate (+/-13)
    y_tr = y_out if s > 0 else y_in      # XZ extrudes along -Y, so shift accordingly
    plate = (cq.Workplane("XZ")
             .moveTo(PIV[0], (BASE_T + PIV[1])/2).rect(24, PIV[1]-BASE_T)
             .extrude(PLATE_T)
             .union(cq.Workplane("XZ").center(*PIV).circle(12).extrude(PLATE_T))
             .translate((0, y_tr, 0)))
    plate = plate.faces(">Y" if s > 0 else "<Y").workplane() \
                 .circle(PIN_D/2).cutThruAll()
    # arc slot: stop pin sweeps phi = tilt-90 deg, i.e. -50..-5 deg for 40..85 tilt
    a0, a1 = -50.0, -5.0
    rm = (STOP_R + SLOT_W/2)/math.sqrt(2)
    slot = (cq.Workplane("XZ")
            .moveTo(PIV[0] + STOP_R*math.cos(math.radians(a0)), PIV[1] + STOP_R*math.sin(math.radians(a0)))
            .threePointArc((PIV[0] + rm*math.cos(math.radians((a0+a1)/2)),
                            PIV[1] + rm*math.sin(math.radians((a0+a1)/2))),
                           (PIV[0] + STOP_R*math.cos(math.radians(a1)), PIV[1] + STOP_R*math.sin(math.radians(a1))))
            .lineTo(PIV[0] + (STOP_R+SLOT_W)*math.cos(math.radians(a1)), PIV[1] + (STOP_R+SLOT_W)*math.sin(math.radians(a1)))
            .threePointArc((PIV[0] + (STOP_R+SLOT_W)*rm/STOP_R*math.cos(math.radians((a0+a1)/2)),
                            PIV[1] + (STOP_R+SLOT_W)*rm/STOP_R*math.sin(math.radians((a0+a1)/2))),
                           (PIV[0] + (STOP_R+SLOT_W)*math.cos(math.radians(a0)), PIV[1] + (STOP_R+SLOT_W)*math.sin(math.radians(a0))))
            .close().extrude(PLATE_T)
            .translate((0, y_tr, 0)))
    plate = plate.cut(slot)
    # knurled friction knob on outer face
    y_k = y_out + s*4
    knob = (cq.Workplane("XZ").center(*PIV).circle(9).extrude(4)
            .translate((0, y_k, 0)))
    for k in range(8):
        a = math.radians(k*45)
        knob = knob.cut(cq.Workplane("XZ")
                        .center(PIV[0] + 9*math.cos(a), PIV[1] + 9*math.sin(a))
                        .circle(1.2).extrude(4)
                        .translate((0, y_k, 0)))
    base = base.union(plate).union(knob)

# ---- three rear ridges on base top (prop-leg angle stops) ----
for xr in (-30.0, -36.0, -42.0):
    base = base.union(cq.Workplane("XY", origin=(0, 0, BASE_T))
                      .center(xr, 0).rect(3, 36).extrude(2))

# ---- cradle arm: hub, shaft, cradle head with lined U-slot ----
hub = (cq.Workplane("XZ").center(*PIV).circle(HUB_D/2).extrude(HUB_W)
       .translate((0, HUB_W/2, 0)))
hub = hub.cut(cq.Workplane("XZ").center(*PIV).circle(PIN_D/2).extrude(HUB_W)
              .translate((0, HUB_W/2, 0)))
# 12 mm long M5 pivot pin, press-fit through hub into tower plate holes
pin = cq.Workplane("XZ").center(*PIV).circle(PIN_D/2).extrude(PIN_L).translate((0, PIN_L/2, 0))
# tilt-stop pin across the gap, rides in both arc slots
stop = (cq.Workplane("XZ").center(PIV[0] + STOP_R*ux, PIV[1] + STOP_R*uz)
        .circle(STOP_D/2).extrude(2*(GAP_HALF + PLATE_T))
        .translate((0, GAP_HALF + PLATE_T, 0)))
shaft = (cq.Workplane("XZ")
         .moveTo(*P(45)).rect(90, ARM_TH)
         .extrude(ARM_W).translate((0, ARM_W/2, 0)))
head = (cq.Workplane("XZ")
        .moveTo(*P(100)).rect(HEAD_U, HEAD_V)
        .extrude(HEAD_W).translate((0, HEAD_W/2, 0)))
arm = hub.union(pin).union(stop).union(shaft).union(head)
# U-slot: 68 wide, opens at front face, 12 deep; liner recess 2 deeper and 2 wider
uslot = (cq.Workplane("XZ")
         .moveTo(*P(100, USLOT_V/2 + 1)).rect(HEAD_U + 2, USLOT_V + 2)
         .extrude(USLOT_W).translate((0, USLOT_W/2, 0)))
liner = (cq.Workplane("XZ")
         .moveTo(*P(100, LINER + USLOT_V/2 - (USLOT_V)/2 + 1)).rect(HEAD_U + 2, USLOT_V + 2*LINER + 2)
         .extrude(USLOT_W + 2*LINER).translate((0, (USLOT_W + 2*LINER)/2, 0)))
arm = arm.cut(uslot).cut(liner)

# ---- rear prop leg: 90 long, three notches, foot pad ----
A = P(62.0)                                   # leg attaches to arm at 62 mm from pivot
wx, wz = FOOT[0] - A[0], FOOT[1] - A[1]
L = math.hypot(wx, wz)
wx, wz = wx/L, wz/L                           # leg axis (unit)
nx, nz = -wz, wx                              # leg normal (rear side)
leg = (cq.Workplane("XZ")
       .moveTo(A[0] + wx*LEG_L/2 - 4*wx, A[1] + wz*LEG_L/2 - 4*wz)
       .rect(LEG_L + 8, LEG_TH)
       .extrude(LEG_W).translate((0, LEG_W/2, 0)))
for t in (55.0, 67.0, 79.0):                  # three notches on rear edge
    cx, cz = A[0] + wx*t + nx*LEG_TH/2, A[1] + wz*t + nz*LEG_TH/2
    leg = leg.cut(cq.Workplane("XZ").center(cx, cz).circle(3.0).extrude(LEG_W + 2)
                  .translate((0, (LEG_W + 2)/2, 0)))
foot = (cq.Workplane("XY", origin=(0, 0, BASE_T)).center(FOOT[0], 0)
        .rect(14, LEG_W).extrude(5))
leg = leg.union(foot)
# gusset tying leg to arm shaft
gus = (cq.Workplane("XZ").moveTo(*P(62)).rect(16, 14).extrude(16)
       .translate((0, 8, 0)))

result = base.union(arm).union(leg).union(gus)