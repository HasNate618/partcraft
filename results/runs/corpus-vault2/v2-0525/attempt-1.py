import cadquery as cq
import math

# ---------- parameters (mm) ----------
W      = 110.0   # overall width  (X)
BASE_D = 130.0   # base depth     (Y)
BASE_T = 10.0    # base thickness
LIP_H  = 22.0    # front lip height
LIP_D  = 18.0    # front lip depth
ANG    = 55.0    # backrest recline from horizontal (deg)
INC_L  = 145.0   # backrest length (supports phones up to ~160 long)
INC_T  = 14.0    # backrest thickness
Y0     = 45.0    # where the backrest meets the deck (crease = phone seat)

ca = math.cos(math.radians(ANG))
sa = math.sin(math.radians(ANG))

tf = (Y0 + INC_L * ca, BASE_T + INC_L * sa)      # top of backrest, front face
tb = (tf[0] + INC_T * sa, tf[1] - INC_T * ca)    # top of backrest, back face
yb = tb[0] - (tb[1] - BASE_T) * ca / sa          # back face where it meets the deck

profile = [
    (0.0, 0.0),
    (BASE_D, 0.0),
    (BASE_D, BASE_T),
    (yb, BASE_T),
    tb,
    tf,
    (Y0, BASE_T),
    (LIP_D, BASE_T),
    (LIP_D, LIP_H),
    (0.0, LIP_H),
]

stand = cq.Workplane("YZ").polyline(profile).close().extrude(W / 2, both=True)

# cable pass-through slot in the front lip
stand = stand.cut(
    cq.Workplane("XY").box(20, LIP_D + 4, 7).translate((0, LIP_D / 2 - 1, BASE_T + 3.5))
)

# shallow accessory tray in the rear deck
stand = stand.cut(
    cq.Workplane("XY").workplane(offset=BASE_T).center(0, 98).rect(70, 36)
    .vertices().fillet(9).extrude(-3)
)

# ---------- softening ----------
stand = (stand.edges("|Z")
         .filter(lambda e: abs(e.center().y) < 1.0 and abs(e.center().x) > 50.0)
         .fillet(14))                       # front corners of the lip/base
stand = (stand.edges("|Z")
         .filter(lambda e: e.center().y > BASE_D - 1.0)
         .fillet(4))                        # rear corners of the base
stand = (stand.edges("|X")
         .filter(lambda e: abs(e.center().z - LIP_H) < 0.5)
         .fillet(3))                        # lip top edges
stand = (stand.edges("|X")
         .filter(lambda e: e.center().z > 115.0)
         .fillet(5))                        # backrest top edges

result = stand
print("solids:", len(result.solids()))
print("bbox:", result.val().BoundingBox())