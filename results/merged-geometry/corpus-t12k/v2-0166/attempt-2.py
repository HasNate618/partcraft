import cadquery as cq
from math import sqrt

W = 25.0            # strap width (X)
hh = 1.5            # half thickness

# ---- centreline / key geometry in the YZ plane -------------------------
# u = global Y (forward), v = global Z (up)
vc       = 74.5     # hook arc centre height -> top of hook = 90
R_out    = 15.5     # hook outer radius
Rh_in    = 12.5     # hook inner radius (25 mm opening)
lc       = -14.0    # short back leg centreline
fcu      =  14.0    # main strap (front leg) centreline
leg_bot  = 54.0     # bottom end of the short back leg

# lower arm
arm_v    = 1.5      # arm centreline height (arm 0..3)
Rb_c     = 8.0      # arm bend centreline radius
bu, bv   = 22.0, arm_v + Rb_c        # bend centre  (22, 9.5)
lip_c_u  = 49.0     # lip centreline u
lip_R    = 3.0      # lip bend centreline radius
lu, lv   = lip_c_u - lip_R, arm_v + lip_R   # (46, 4.5) lip bend centre
lip_top  = arm_v + 10.0             # lip cap centre -> lip top at 13 (10 above arm face)

pts = []

# outer face of short back leg, going up
pts.append(('l', (lc - hh, leg_bot), (lc - hh, vc)))
# hook outer arc
pts.append(('a', (0.0, vc + R_out), (fcu + hh, vc)))
# down the front face of the strap
pts.append(('l', (fcu + hh, vc), (fcu + hh, bu)))
# inner field of the arm bend (r = Rb_c - hh)
r_in = Rb_c - hh
pts.append(('a', (bu - r_in*0.7071, bv - r_in*0.7071), (bu, bv - r_in)))
# along arm top face
pts.append(('l', (bu, arm_v + hh), (lu, arm_v + hh)))
# lip inner arc
pts.append(('a', (lu + hh*0.7071, lv - hh*0.7071), (lu + hh, lv)))
# up lip back face
pts.append(('l', (lu + hh, lv), (lu + hh, lip_top)))
# lip top cap (semicircle)
pts.append(('a', (lip_c_u, lip_top + hh), (lu + 2*lip_R + hh, lip_top)))
# down lip front face
pts.append(('l', (lip_c_u + lip_R + hh, lip_top), (lip_c_u + lip_R + hh, lv)))
# lip outer arc
r_o = lip_R + hh
pts.append(('a', (lu + r_o*0.7071, lv - r_o*0.7071), (lu, arm_v - hh)))
# arm bottom face back to the bend
pts.append(('l', (lu, arm_v - hh), (bu, arm_v - hh)))
# outer arm bend
R_o = Rb_c + hh
pts.append(('a', (bu - R_o*0.7071, bv - R_o*0.7071), (fcu - hh, bv)))
# up the back face of the strap
pts.append(('l', (fcu - hh, bv), (fcu - hh, vc)))
# hook inner arc
pts.append(('a', (0.0, vc + Rh_in), (lc + hh, vc)))
# down the inner face of the short leg
pts.append(('l', (lc + hh, vc), (lc + hh, leg_bot)))
# end cap of the short leg
pts.append(('a', (lc, leg_bot - hh), (lc - hh, leg_bot)))

wp = cq.Workplane("YZ")
wp = wp.moveTo(*pts[0][1])
for kind, mid, end in pts:
    if kind == 'l':
        wp = wp.lineTo(*end)
    else:
        wp = wp.threePointArc(mid, end)
wp = wp.close()

body = wp.extrude(W).translate((-W/2.0, 0, 0))

# two 4 mm drainage holes through the arm
for u in (30.0, 40.0):
    body = body.cut(
        cq.Workplane("XY").center(0, u).circle(2.0)
        .extrude(20).translate((0, 0, -5))
    )

result = body