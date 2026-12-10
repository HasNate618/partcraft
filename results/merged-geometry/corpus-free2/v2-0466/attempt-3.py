import cadquery as cq

W, D, H = 248.0, 180.0, 60.0      # 260 wide requested; reduced to fit the 250 mm bed
TOP_T, SIDE_T, BACK_T = 6.0, 6.0, 5.0
R = 3.0
IN_W = W - 2 * SIDE_T            # 236
INNER_H = H - TOP_T              # 54
BACK_IN_Y = -D / 2 + BACK_T      # -85
FRONT_Y = D / 2                  # 90

NOTCH_W, NOTCH_H = 40.0, 20.0
SLOT_L, SLOT_W = 20.0, 6.0
XS = [-105.0 + 30.0 * i for i in range(8)]   # 30 mm pitch
YS = [-50.0, 0.0, 50.0]                       # three vent rows

# 1. outer envelope: 248 x 180 x 60 with 3 mm vertical corner radii
part = (cq.Workplane("XY").rect(W, D).extrude(H)
        .edges("|Z").fillet(R))
# 3 mm fillet around the top perimeter (done before any cuts so it stays a clean loop)
part = part.faces(">Z").edges().fillet(R)

# 2. hollow the frame: 6 mm side walls, 5 mm back wall, 6 mm top plate, open front & bottom
cav_y0, cav_y1 = BACK_IN_Y, FRONT_Y + 5.0
cavity = (cq.Workplane("XY")
          .box(IN_W, cav_y1 - cav_y0, INNER_H + 1.0, centered=(True, True, False))
          .translate((0, (cav_y0 + cav_y1) / 2.0, -1.0)))
part = part.cut(cavity)

# 3. 40 mm cable notch at the rear centre, open at the bottom
notch = (cq.Workplane("XY")
         .box(NOTCH_W, BACK_T + 10.0, NOTCH_H + 1.0, centered=(True, True, False))
         .translate((0, -D / 2 + BACK_T / 2.0, -1.0)))
part = part.cut(notch)

# 4. ventilation slots: 20 mm long x 6 mm wide, 30 mm pitch, three rows
pts = [(x, y) for y in YS for x in XS]
slots = (cq.Workplane("XY")
         .workplane(offset=INNER_H - 1.0)
         .pushPoints(pts)
         .slot2D(SLOT_L, SLOT_W, angle=90)
         .extrude(TOP_T + 4.0))
part = part.cut(slots)

result = part