import cadquery as cq

# ----------------- parameters (mm)
BAR_D      = 15.0            # towel bar diameter it snaps onto
COLLAR_OD  = 20.0            # 20 mm C-clamp outside diameter
WALL       = 3.0             # wall thickness
BORE       = COLLAR_OD - 2*WALL     # 14 mm bore -> 3 mm walls, snap fit on 15 mm bar
MOUTH      = 12.0            # snap mouth width
COLLAR_LEN = 20.0            # C-clamp length along the bar
TOTAL_LEN  = 70.0            # overall length along the bar
LEVER_LEN  = 40.0            # spring lever length
WIDTH      = 25.0            # lever width

X0 = -TOTAL_LEN/2.0                  # -35
X1 =  TOTAL_LEN/2.0                  # +35
COL_X0, COL_X1 = X0, X0 + COLLAR_LEN # -35 .. -15
ROOT_X0, ROOT_X1 = -25.0, -5.0       # root rib (10 mm overlap onto collar)
LEV_X0,  LEV_X1  = -5.0, 35.0        # 40 mm lever

Y_IN  = 8.0                  # blade inner face at root (0.5 mm clear of 15 mm bar)
Y_OUT = 11.0                 # blade outer face at root (3 mm thick)
Y_IN_TIP  = 11.0             # tapered jaw: opens up toward the free end
Y_OUT_TIP = 14.0

Z_BOT, Z_TOP = -10.0, 15.0   # lever sits flat on the collar's tangent for printing

# ----------------- C-clamp collar
collar = (
    cq.Workplane("YZ")
    .circle(COLLAR_OD/2.0)
    .circle(BORE/2.0)
    .extrude(COLLAR_LEN)
    .translate((COL_X0, 0, 0))
)

# snap mouth: open slot at the top of the collar
mouth = (
    cq.Workplane("XY")
    .box(200, MOUTH, 40, centered=False)
    .translate((-100, -MOUTH/2.0, 2.0))
)
collar = collar.cut(mouth)

# ----------------- spring lever + root rib (flat blade, 25 mm wide, 3 mm thick)
profile = [
    (ROOT_X0, Y_IN),
    (LEV_X0,  Y_IN),
    (LEV_X1,  Y_IN_TIP),
    (LEV_X1,  Y_OUT_TIP),
    (LEV_X0,  Y_OUT),
    (ROOT_X0, Y_OUT),
]

lever = (
    cq.Workplane("XY")
    .polyline(profile)
    .close()
    .extrude(WIDTH)
    .translate((0, 0, Z_BOT))
)

body = collar.union(lever)

# soften the free end of the lever
body = body.edges(cq.selectors.BoxSelector((LEV_X1-0.2, -50, -50), (LEV_X1+2, 50, 50))).fillet(1.0)

result = body