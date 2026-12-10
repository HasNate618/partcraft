import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 240.0, 90.0, 80.0        # outer envelope: long, wide, tall
T_WALL, T_FLOOR = 3.0, 4.0         # wall / floor thickness
R_OUT = 8.0                        # outer vertical corner radius
R_IN = 5.0                         # inner wall corner radius (8 - 3)
LIP_W = 10.0                       # rim lip width = material thickness at the top
LIP_IN = LIP_W - T_WALL            # 7.0 inward lip thickening
LIP_H = 10.0                       # straight rim band height
R_LIP = 4.0                        # rim lip inner corner radius
DRAIN_D = 6.0                      # drain hole diameter
HX, HY = 130.0, 25.0               # drain hole centres

Z_LIP = H - LIP_H                  # 70 : bottom of straight rim band
Z_TRANS = Z_LIP - 10.0             # 60 : start of tapered lip underside (~35 deg, printable)

in_L, in_W = L - 2 * T_WALL, W - 2 * T_WALL          # 344 x 84 cavity
lip_L, lip_W = in_L - 2 * LIP_IN, in_W - 2 * LIP_IN  # 330 x 70 opening at the rim


def rounded_block(w, h, z0, z1, r):
    """Box w x h spanning z0..z1 with rounded vertical corners."""
    return (cq.Workplane("XY")
            .box(w, h, z1 - z0, centered=(True, True, False))
            .edges("|Z").fillet(r)
            .translate((0, 0, z0)))


# ---------------- outer shell ----------------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(R_OUT))

# ---------------- cavity: straight walls -> tapered rim underside -> rim band ----
cav_low = rounded_block(in_L, in_W, T_FLOOR, Z_TRANS, R_IN)
lip_blk = rounded_block(lip_L, lip_W, Z_LIP, H + 1.0, R_LIP)

w1 = cav_low.faces(">Z").wires().val()
w2 = lip_blk.faces("<Z").wires().val()
trans = cq.Solid.makeLoft([w1, w2], ruled=True)

part = outer.cut(cav_low).cut(trans).cut(lip_blk)

# ---------------- four drain holes through the floor ----------------
holes = (cq.Workplane("XY")
         .workplane(offset=-1.0)
         .pushPoints([(-HX, -HY), (HX, -HY), (-HX, HY), (HX, HY)])
         .circle(DRAIN_D / 2.0)
         .extrude(T_FLOOR + 2.0))

result = part.cut(holes)