import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
L       = 240.0          # overall length (X)
D       = 110.0          # overall depth  (Y)
BASE_T  = 3.0            # floor thickness
RIM_T   = 4.0            # wall thickness
RIM_H   = 20.0           # front / side rim height
BACK_T  = 5.0            # rear (mounting) wall thickness
BACK_H  = 34.0           # rear wall height
R_OUT   = 12.0           # outer corner radius
R_IN    = R_OUT - RIM_T  # inner corner radius

# ---------------- shell (cup) ----------------
outer = (cq.Workplane("XY")
         .rect(L, D)
         .extrude(BACK_H)
         .edges("|Z").fillet(R_OUT))

inner = (cq.Workplane("XY")
         .rect(L - 2*RIM_T, D - 2*RIM_T)
         .extrude(BACK_H)
         .translate((0, 0, BASE_T))
         .edges("|Z").fillet(R_IN))

tray = outer.cut(inner)

# ---------------- lower the front + side rim to RIM_H ----------------
y_back = -D/2 + BACK_T                      # inner face of the rear wall
trim = (cq.Workplane("XY")
        .box(L + 40, D + 40, 60.0, centered=(True, False, False))
        .translate((0.0, y_back, RIM_H)))
tray = tray.cut(trim)

# ---------------- drainage slots in the floor ----------------
for i in range(9):
    x = -104.0 + i*26.0
    slot = (cq.Workplane("XY").center(x, 0)
            .rect(4.0, 46.0)
            .extrude(BASE_T + 6)
            .translate((0, 0, -3)))
    tray = tray.cut(slot)

# ---------------- keyhole mounting slots in the rear wall ----------------
def keyhole(x_c):
    head = (cq.Workplane("XZ").center(x_c, 25.0).circle(5.0)
            .extrude(40, both=True))
    neck = (cq.Workplane("XZ").center(x_c, 20.0).rect(4.4, 12.0)
            .extrude(40, both=True))
    return head.union(neck)

for xc in (-90.0, 90.0):
    tray = tray.cut(keyhole(xc))

# ---------------- soften the rim edges ----------------
tray = tray.edges(selectors.BoxSelector((-L, -D, RIM_H - 0.7),
                                        (L, D, RIM_H + 0.7))).fillet(1.0)
tray = tray.edges(selectors.BoxSelector((-L, -D, BACK_H - 0.7),
                                        (L, D, BACK_H + 0.7))).fillet(1.0)

result = tray