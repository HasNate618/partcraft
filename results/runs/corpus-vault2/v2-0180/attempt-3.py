import cadquery as cq

# ---------------- parameters (mm) ----------------
BASE_R = 45.0        # 90 mm dia base
BASE_T = 4.0         # 4 mm thick base
H = 60.0             # overall height
CUP_R = 20.0         # 40 mm outer body
CAV_R = 17.0         # 34 mm cavity -> 3 mm wall
TAPER_TOP_R = 12.0   # 24 mm bore at top of grip taper
TAPER_BOT_R = 9.8    # 19.6 mm throat, grips a 20 mm handle
FUN_Z = 38.0         # start of 45 deg funnel (cavity wall top)
TAP_Z = 45.0         # bottom of the 15 mm grip taper
BEAD_R = 1.5         # 3 mm rim bead

# ---------------- single revolved profile, all fillets tangent ----------------
p = (cq.Workplane("XZ")
     .moveTo(0.0, 0.0)
     .lineTo(43.8, 0.0)                                   # bottom face
     .threePointArc((44.6485, 0.3515), (45.0, 1.2))       # base bottom round-over
     .lineTo(45.0, 2.8)                                   # base side wall
     .threePointArc((44.6485, 3.6485), (43.8, 4.0))       # base top round-over
     .lineTo(22.0, 4.0)                                   # base top face
     .threePointArc((20.5858, 4.5858), (20.0, 6.0))       # fillet at foot of body
     .lineTo(20.0, 56.3436)                               # outer wall
     .threePointArc((20.1434, 56.8004), (20.5217, 57.0937))  # blend under bead
     .threePointArc((21.4764, 58.7651), (20.0, 60.0))     # 3 mm rim bead
     .lineTo(12.864, 60.0)                                # top face
     .threePointArc((12.210, 59.757), (11.875, 59.145))   # bore rim round-over
     .lineTo(9.874, 45.505)                               # grip taper
     .threePointArc((9.9166, 45.0396), (10.1658, 44.6445))  # throat fillet
     .lineTo(15.3057, 39.6472)                            # 45 deg funnel
     .threePointArc((16.3913, 39.4453), (17.0, 40.3659))  # funnel top fillet
     .lineTo(17.0, 5.5)                                   # cavity wall
     .threePointArc((17.4393, 4.4393), (18.5, 4.0))       # cavity floor fillet
     .lineTo(0.0, 4.0)                                    # cavity floor
     .close())
body = p.revolve(360, (0, 0), (0, 1))

# ---------------- four drainage slots, 8 mm wide, 25 mm up from base ----------------
slot = (cq.Workplane("XY")
        .box(8.0, 8.0, 25.0, centered=(True, True, False))
        .translate((0, 19.0, 4.0))
        .edges().fillet(1.0))
for i in range(4):
    body = body.cut(slot.rotate((0, 0, 0), (0, 0, 1), 90 * i))

result = body