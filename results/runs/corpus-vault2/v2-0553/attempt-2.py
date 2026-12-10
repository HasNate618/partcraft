import cadquery as cq
import math

# ---------------- Parameters (mm) ----------------
W_TOP, W_BOT, DEPTH, HEIGHT = 450.0, 550.0, 240.0, 90.0
T_TOP, T_WALL = 12.0, 6.0     # top plate thickness / side wall thickness
R_IN = 5.0                    # fillet where walls meet the top underside

hb, ht = W_BOT / 2.0, W_TOP / 2.0
roof_z = HEIGHT - T_TOP                     # 78

# side wall: slope vector (bottom->top) and inward unit normal
ux, uz = ht - hb, HEIGHT                    # (-50, 90)
L = math.hypot(ux, uz)
inx, inz = -uz / L, ux / L
m = ux / uz                                 # dx/dz along the wall

# inner wall face = outer face offset T_WALL inward (perpendicular)
px, pz = hb + T_WALL * inx, T_WALL * inz
xb = px - pz * m                            # cavity half width at z=0
xt = px + (roof_z - pz) * m                 # cavity half width at z=roof_z

def corner_arc(c, u1, u2, R):
    """Fillet of radius R at corner c; u1,u2 = directions from c into the void."""
    n1, n2 = math.hypot(*u1), math.hypot(*u2)
    u1, u2 = (u1[0] / n1, u1[1] / n1), (u2[0] / n2, u2[1] / n2)
    ang = math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1])))
    t = R / math.tan(ang / 2.0)
    d = R / math.sin(ang / 2.0)
    bx, bz = u1[0] + u2[0], u1[1] + u2[1]
    bn = math.hypot(bx, bz)
    bx, bz = bx / bn, bz / bn
    return ((c[0] + t * u1[0], c[1] + t * u1[1]),
            (c[0] + (d - R) * bx, c[1] + (d - R) * bz),
            (c[0] + t * u2[0], c[1] + t * u2[1]))

wd = (-ux / L, -uz / L)                     # down the right wall face

# --- outer prism (trapezoid, extruded through the depth) ---
outer = (cq.Workplane("XZ")
         .polyline([(-hb, 0.0), (hb, 0.0), (ht, HEIGHT), (-ht, HEIGHT)]).close()
         .extrude(DEPTH / 2.0, both=True))

# --- cavity (open front, back and bottom) with filleted roof corners ---
p1r, mr, p2r = corner_arc((xt, roof_z), wd, (-1.0, 0.0), R_IN)
p1l, ml, p2l = corner_arc((-xt, roof_z), (1.0, 0.0), (-wd[0], wd[1]), R_IN)

cavity = (cq.Workplane("XZ")
          .moveTo(xb, 0.0)
          .lineTo(*p1r).threePointArc(mr, p2r)
          .lineTo(*p1l).threePointArc(ml, p2l)
          .lineTo(-xb, 0.0)
          .close()
          .extrude(DEPTH / 2.0 + 5.0, both=True))

result = outer.cut(cavity)