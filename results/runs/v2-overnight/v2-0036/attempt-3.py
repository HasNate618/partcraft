import cadquery as cq
import math

BASE_D, BASE_T = 130.0, 20.0
WASHER_D, WASHER_DEPTH = 61.0, 5.0
PIV = (-20.0, 40.0)
PLATE_T, GAP_HALF = 6.0, 7.0
HUB_W, HUB_D = 12.0, 28.0
PIN_D, PIN_L = 5.0, 12.0
STOP_R, STOP_D = 9.0, 4.0
SLOT_W = 4.6
TILT = 65.0
ARM_L, ARM_W, ARM_TH = 110.0, 12.0, 18.0
HEAD_W, HEAD_U, HEAD_V = 84.0, 20.0, 36.0
USLOT_W, USLOT_V, LINER = 68.0, 12.0, 2.0
LEG_L, LEG_W, LEG_TH = 90.0, 20.0, 8.0
FOOT = (-42.0, 20.0)

th = math.radians(TILT)
ux, uz = math.cos(th), math.sin(th)
vx, vz = -uz, ux

def P(d, e=0.0):
    return (PIV[0] + d*ux + e*vx, PIV[1] + d*uz + e*vz)

def report(name, wp):
    solids = wp.val().Solids()
    print(name, len(solids), [tuple(round(c,1) for c in (s.BoundingBox().xmin, s.BoundingBox().xmax, s.BoundingBox().ymin, s.BoundingBox().ymax, s.BoundingBox().zmin, s.BoundingBox().zmax)) for s in solids])

base = cq.Workplane("XY").circle(BASE_D/2).extrude(BASE_T)
base = base.faces("<Z").workplane().circle(WASHER_D/2).cutBlind(-WASHER_DEPTH)
base = base.faces("<Z").workplane(centerOption="ProjectedOrigin").center(0, -WASHER_D/2) \
           .circle(6.0).cutBlind(-WASHER_DEPTH)
report("base", base)

for s in (1, -1):
    y_in = s*GAP_HALF
    y_out = s*(GAP_HALF + PLATE_T)
    y_tr = y_out if s > 0 else y_in
    plate = (cq.Workplane("XZ")
             .moveTo(PIV[0], (BASE_T + PIV[1])/2).rect(24, PIV[1]-BASE_T)
             .extrude(PLATE_T)
             .union(cq.Workplane("XZ").center(*PIV).circle(12).extrude(PLATE_T))
             .translate((0, y_tr, 0)))
    plate = plate.faces(">Y" if s > 0 else "<Y").workplane() \
                 .circle(PIN_D/2).cutThruAll()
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
    report("plate%d" % s, plate)
    y_k = y_out + s*4
    knob = (cq.Workplane("XZ").center(*PIV).circle(9).extrude(4)
            .translate((0, y_k, 0)))
    for k in range(8):
        a = math.radians(k*45)
        knob = knob.cut(cq.Workplane("XZ")
                        .center(PIV[0] + 9*math.cos(a), PIV[1] + 9*math.sin(a))
                        .circle(1.2).extrude(4)
                        .translate((0, y_k, 0)))
    report("knob%d" % s, knob)
    base = base.union(plate).union(knob)
report("base+tower", base)

for xr in (-30.0, -36.0, -42.0):
    base = base.union(cq.Workplane("XY", origin=(0, 0, BASE_T))
                      .center(xr, 0).rect(3, 36).extrude(2))
report("base+ridges", base)

hub = (cq.Workplane("XZ").center(*PIV).circle(HUB_D/2).extrude(HUB_W)
       .translate((0, HUB_W/2, 0)))
hub = hub.cut(cq.Workplane("XZ").center(*PIV).circle(PIN_D/2).extrude(HUB_W)
              .translate((0, HUB_W/2, 0)))
pin = cq.Workplane("XZ").center(*PIV).circle(PIN_D/2).extrude(PIN_L).translate((0, PIN_L/2, 0))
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
report("arm-raw", arm)
uslot = (cq.Workplane("XZ")
         .moveTo(*P(100, USLOT_V/2 + 1)).rect(HEAD_U + 2, USLOT_V + 2)
         .extrude(USLOT_W).translate((0, USLOT_W/2, 0)))
liner = (cq.Workplane("XZ")
         .moveTo(*P(100, LINER + USLOT_V/2 - (USLOT_V)/2 + 1)).rect(HEAD_U + 2, USLOT_V + 2*LINER + 2)
         .extrude(USLOT_W + 2*LINER).translate((0, (USLOT_W + 2*LINER)/2, 0)))
arm = arm.cut(uslot).cut(liner)
report("arm-cut", arm)

A = P(62.0)
wx, wz = FOOT[0] - A[0], FOOT[1] - A[1]
L = math.hypot(wx, wz)
wx, wz = wx/L, wz/L
nx, nz = -wz, wx
leg = (cq.Workplane("XZ")
       .moveTo(A[0] + wx*LEG_L/2 - 4*wx, A[1] + wz*LEG_L/2 - 4*wz)
       .rect(LEG_L + 8, LEG_TH)
       .extrude(LEG_W).translate((0, LEG_W/2, 0)))
for t in (55.0, 67.0, 79.0):
    cx, cz = A[0] + wx*t + nx*LEG_TH/2, A[1] + wz*t + nz*LEG_TH/2
    leg = leg.cut(cq.Workplane("XZ").center(cx, cz).circle(3.0).extrude(LEG_W + 2)
                  .translate((0, (LEG_W + 2)/2, 0)))
foot = (cq.Workplane("XY", origin=(0, 0, BASE_T)).center(FOOT[0], 0)
        .rect(14, LEG_W).extrude(5))
leg = leg.union(foot)
report("leg", leg)
gus = (cq.Workplane("XZ").moveTo(*P(62)).rect(16, 14).extrude(16)
       .translate((0, 8, 0)))
report("gus", gus)

result = base.union(arm).union(leg).union(gus)
report("final", result)