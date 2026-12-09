import cadquery as cq
import math

rad = math.radians(20)
T = math.tan(rad)
C = math.cos(rad)
S = math.sin(rad)

BASE_T = 16.0     # base slab thickness
W = 150.0         # overall width (Y)
D = 125.0         # overall depth (X)
H = 100.0         # back height
XS = 74.0         # x of the tablet back plane where it meets the slot floor
SLOT = 12.0       # tablet pocket thickness (fits tablets / slim cases)
LIP_T = 15.0      # front lip wall thickness (perpendicular)
LIP_TOP = 46.0    # height of the front lip

P1 = lambda z: XS + (z - BASE_T) * T              # tablet back plane (rear support)
P2 = lambda z: XS - SLOT / C + (z - BASE_T) * T   # tablet front plane (lip rear face)
P3 = lambda z: P2(z) - LIP_T / C                  # lip front face

z_floor = BASE_T - SLOT * S                       # slot floor dips to here at the back

profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, H),
    (P1(H), H),
    (P1(z_floor), z_floor),
    (P2(BASE_T), BASE_T),
    (P2(LIP_TOP), LIP_TOP),
    (P3(LIP_TOP), LIP_TOP),
    (P3(BASE_T), BASE_T),
]

# main body: profile extruded across the width
body = (cq.Workplane("XZ")
        .polyline(profile).close()
        .extrude(W)
        .translate((0, W / 2.0, 0)))

# soften every cross-section corner
body = body.edges("|Y").fillet(3.0)

# stylus socket: 12 mm dia, 12 mm deep, in the front tray
socket = (cq.Workplane("XY").center(17, -45).circle(6.0)
          .extrude(20).translate((0, 0, BASE_T - 12)))
body = body.cut(socket)

# shallow catch-all dish for earbuds / ring
dish = cq.Sketch().rect(26, 55).vertices().fillet(8)
pocket = (cq.Workplane("XY").center(20, 22).placeSketch(dish)
          .extrude(5).translate((0, 0, BASE_T - 5)))
body = body.cut(pocket)

result = body