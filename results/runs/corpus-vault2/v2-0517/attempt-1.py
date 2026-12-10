import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W          = 90.0    # overall width
BASE_BACK  = 60.0    # base extends this far behind the phone seat
BASE_FRONT = 22.0    # base front edge (x)
BASE_T     = 6.0     # base thickness
SEAT       = 11.0    # phone seat depth (back-plate face -> lip inner face)
LIP_T      = 8.0     # lip thickness
LIP_H      = 14.0    # lip height above the base top
TILT       = 20.0    # lean-back angle from vertical (deg)
PLATE_T    = 7.0     # back-plate thickness
PLATE_L    = 118.0   # back-plate length along its incline
SLOT_W     = 16.0    # charging-cable slot width
SLOT_FLOOR = 5.0     # slot floor height above the base top

a  = math.radians(TILT)
sa, ca = math.sin(a), math.cos(a)

# back-plate geometry: front face passes through (0,0) leaning back by TILT
pG = (-PLATE_L * sa, PLATE_L * ca)                  # top front corner
pH = (pG[0] - PLATE_T * ca, pG[1] - PLATE_T * sa)   # top back corner
d  = pH[1] / ca
pI = (pH[0] + d * sa, 0.0)                          # back face meets base top

# side profile, CCW in the XZ plane
pts = [
    (-BASE_BACK, -BASE_T),                       # A rear bottom
    ( BASE_FRONT, -BASE_T),                      # B front bottom
    ( BASE_FRONT, LIP_H),                        # C lip top front
    ( BASE_FRONT - LIP_T, LIP_H),                # D lip top inner
    ( BASE_FRONT - LIP_T, 0.0),                  # E lip bottom / base top
    ( 0.0, 0.0),                                 # F seat back / plate front foot
    pG,                                          # G plate top front
    pH,                                          # H plate top back
    pI,                                          # I plate back foot on base top
    (-BASE_BACK, 0.0),                           # J base top rear
]

part = cq.Workplane("XZ").polyline(pts).close().extrude(W / 2.0, both=True)

# round the vertical corners of the base (rear) and the lip (front)
vertical = part.edges("|Z").filter(lambda e: abs(e.Center().x + BASE_BACK) < 0.5
                                             or abs(e.Center().x - BASE_FRONT) < 0.5)
part = part.fillet(8.0, vertical)

# charging-cable slot through the lip
slot = (cq.Workplane("XY")
        .box(40.0, SLOT_W, 30.0, centered=(False, True, False))
        .translate((BASE_FRONT - LIP_T - 6.0, 0.0, SLOT_FLOOR)))
part = part.cut(slot)

# soften the lip top edges and the back-plate top edges
lip_edges  = part.edges("|Y").filter(lambda e: abs(e.Center().z - LIP_H) < 0.5)
part = part.fillet(3.0, lip_edges)
top_edges  = part.edges("|Y").filter(lambda e: e.Center().z > 100.0)
part = part.fillet(3.0, top_edges)

result = part