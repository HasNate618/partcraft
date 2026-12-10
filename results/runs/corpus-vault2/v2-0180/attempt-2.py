import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_R = 45.0        # 90 mm dia base
BASE_T = 4.0         # 4 mm thick base
H = 60.0             # overall height
CUP_R = 20.0         # 40 mm outer body
CAV_R = 17.0         # 34 mm cavity bore -> 3 mm wall
TOP_R = 12.0         # 24 mm at top of grip taper
THROAT_R = 9.8       # 19.6 mm throat (grips a 20 mm handle)
FUN_Z = 38.0         # top of straight cavity wall
TAP_Z = 45.0         # bottom of the 15 mm grip taper
BEAD_R = 1.5         # 3 mm rim bead

# ---------------- one revolved profile for the whole body ----------------
p = (cq.Workplane("XZ")
     .moveTo(0, 0)
     .lineTo(BASE_R - 1.5, 0)                       # bottom face
     .threePointArc((BASE_R - 0.44, 0.44), (BASE_R, 1.5))   # bottom round-over
     .lineTo(BASE_R, 2.8)                           # base side wall
     .threePointArc((BASE_R - 1.27, 3.56), (BASE_R - 1.8, 4.0))  # base top round-over
     .lineTo(22.0, 4.0)                             # base top face
     .threePointArc((21.0, 4.59), (20.0, 6.0))      # fillet at foot of body
     .lineTo(20.0, 56.34)                           # outer wall
     .threePointArc((20.26, 56.66), (20.52, 57.09)) # blend under bead
     .threePointArc((21.5, 58.5), (20.0, 60.0))     # 3 mm rim bead
     .lineTo(12.86, 60.0)                           # top face
     .threePointArc((12.44, 59.58), (11.875, 59.15))  # bore rim round-over
     .lineTo(THROAT_R, TAP_Z)                       # 15 mm grip taper
     .threePointArc((9.33, 44.68), (10.17, 44.65))  # throat fillet
     .lineTo(CAV_R, FUN_Z)                          # 45 deg funnel
     .threePointArc((16.41, 37.41), (17.0, 36.0))   # funnel top fillet
     .lineTo(CAV_R, 5.5)                            # cavity wall
     .threePointArc((16.41, 4.59), (15.5, 4.0))     # cavity floor fillet
     .lineTo(0, 4.0)                                # cavity floor
     .close())
body = p.revolve(360, (0, 0), (0, 1))

# ---------------- four drainage slots ----------------
slot = (cq.Workplane("XY")
        .box(8.0, 8.0, 25.0, centered=(True, True, False))
        .translate((0, 19.0, 4.0))
        .edges().fillet(1.0))
for i in range(4):
    body = body.cut(slot.rotate((0, 0, 0), (0, 0, 1), 90 * i))

result = body