import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 350.0, 90.0, 80.0        # outer envelope: long, wide, tall
T_WALL, T_FLOOR = 3.0, 4.0         # wall / floor thickness
R_OUT = 8.0                        # outer vertical corner radius
R_IN = R_OUT - T_WALL              # 5.0 inner corner radius
LIP_W = 10.0                       # rim lip width (total material at the top)
LIP_IN = LIP_W - T_WALL            # 7.0 lip thickening inwards
LIP_H = 10.0                       # straight rim band height
R_LIP = 4.0                        # rim lip inner corner radius
DRAIN_D = 6.0                      # drain hole diameter
HX, HY = 130.0, 25.0               # drain hole positions

Z_LIP = H - LIP_H                  # 70 : bottom of straight rim band
Z_TRANS = Z_LIP - 10.0             # 60 : start of tapered lip underside (~35 deg, printable)

# ---------------- outer shell with rounded vertical corners ----------------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(R_OUT))

# ---------------- inner cavity ----------------
in_L, in_W = L - 2 * T_WALL, W - 2 * T_WALL        # 344 x 84
lip_L, lip_W = in_L - 2 * LIP_IN, in_W - 2 * LIP_IN  # 330 x 70

cav = (cq.Workplane("XY")
       .workplane(offset=T_FLOOR)
       .rect(in_L, in_W).vertices().fillet(R_IN)
       .workplane(offset=Z_TRANS - T_FLOOR)
       .rect(in_L, in_W).vertices().fillet(R_IN)
       .workplane(offset=Z_LIP - Z_TRANS)
       .rect(lip_L, lip_W).vertices().fillet(R_LIP)
       .workplane(offset=(H + 1.0) - Z_LIP)
       .rect(lip_L, lip_W).vertices().fillet(R_LIP)
       .loft(ruled=True))

part = outer.cut(cav)

# ---------------- four drain holes through the floor ----------------
holes = (cq.Workplane("XY")
         .workplane(offset=-1.0)
         .pushPoints([(-HX, -HY), (HX, -HY), (-HX, HY), (HX, HY)])
         .circle(DRAIN_D / 2.0)
         .extrude(T_FLOOR + 2.0))

result = part.cut(holes)