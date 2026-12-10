import cadquery as cq
from math import sqrt

V = cq.Vector

# ---------------- parameters (mm) ----------------
BORE_R   = 16.0          # 32.0 bore -> 31.8 oversize handlebar
COLLAR_R = 22.0          # 44 OD
H        = 24.0          # clamp width along the bar (print Z)
SLIT_HW  = 1.1           # half width of slit
EAR_X0, EAR_X1 = 1.1, 9.0
EAR_Y0, EAR_Y1 = -33.0, -17.0
BOLT_Y, BOLT_Z = -25.0, 12.0

SAD_X  = 13.0
SAD_Y0, SAD_Y1 = 16.0, 27.0
LIGHT_CY, LIGHT_CZ = 37.0, 12.0
GROOVE_R = 13.2
TIE_X, TIE_Y, TIE_R = 11.0, 21.5, 1.5

def wp(obj):
    if isinstance(obj, cq.Workplane):
        return obj
    return cq.Workplane("XY").newObject([obj])

# ---------------- base solids (all vertical prisms, print Z = bar axis) -------------
collar = cq.Workplane("XY").circle(COLLAR_R).extrude(H)

saddle = (cq.Workplane("XY")
          .box(2 * SAD_X, SAD_Y1 - SAD_Y0, H, centered=(True, True, False))
          .translate((0, (SAD_Y0 + SAD_Y1) / 2.0, 0)))

earA = (cq.Workplane("XY")
        .box(EAR_X1 - EAR_X0, EAR_Y1 - EAR_Y0, H, centered=(True, True, False))
        .translate(((EAR_X0 + EAR_X1) / 2.0, (EAR_Y0 + EAR_Y1) / 2.0, 0)))
earB = (cq.Workplane("XY")
        .box(EAR_X1 - EAR_X0, EAR_Y1 - EAR_Y0, H, centered=(True, True, False))
        .translate((-(EAR_X0 + EAR_X1) / 2.0, (EAR_Y0 + EAR_Y1) / 2.0, 0)))

body = collar.union(saddle).union(earA).union(earB)

# ---------------- cutters ----------------
cuts = []
# bar bore
cuts.append(cq.Workplane("XY").circle(BORE_R).extrude(H + 2).translate((0, 0, -1)))
# lead-in chamfers on the bore
cuts.append(cq.Solid.makeCone(BORE_R + 0.9, BORE_R, 1.2, V(0, 0, H - 1.2), V(0, 0, 1)))
cuts.append(cq.Solid.makeCone(BORE_R + 0.9, BORE_R, 1.2, V(0, 0, 1.2), V(0, 0, -1)))
# clamping slit
cuts.append(cq.Workplane("XY").box(2 * SLIT_HW, 11, H + 2, centered=(True, True, False))
            .translate((0, -17.5, -1)))
# M5 bolt: clearance hole, head counterbore, hex nut pocket
cuts.append(cq.Solid.makeCylinder(2.65, 22.0, V(-11.0, BOLT_Y, BOLT_Z), V(1, 0, 0)))
cuts.append(cq.Solid.makeCylinder(4.75, 6.0, V(3.5, BOLT_Y, BOLT_Z), V(1, 0, 0)))
cuts.append(cq.Workplane("YZ", origin=(-9.0, BOLT_Y, BOLT_Z)).polygon(6, 9.7).extrude(5.0))
# light cradle groove (axis along X, shallow arc, lips at ~41 deg -> printable)
cuts.append(cq.Solid.makeCylinder(GROOVE_R, 26.0, V(-13.0, LIGHT_CY, LIGHT_CZ), V(1, 0, 0)))
# two zip-tie tunnels through the saddle
cuts.append(cq.Solid.makeCylinder(TIE_R, H + 2, V(TIE_X, TIE_Y, -1), V(0, 0, 1)))
cuts.append(cq.Solid.makeCylinder(TIE_R, H + 2, V(-TIE_X, TIE_Y, -1), V(0, 0, 1)))

for c in cuts:
    body = body.cut(wp(c))

result = body