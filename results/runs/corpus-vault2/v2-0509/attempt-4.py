import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W         = 210.0   # overall width  (an A4 sheet is 210 wide)
D         = 150.0   # base depth, front to back
base_t    = 6.0     # base plate thickness
desk_t    = 5.0     # desk panel thickness
desk_len  = 255.0   # desk length measured along the slope
tilt      = 20.0    # desk lean-back angle from vertical (deg)
rib_t     = 8.0     # side rib thickness
lip_t     = 8.0     # front ledge wall thickness
lip_h     = 16.0    # front ledge wall height
shelf     = 20.0    # clear shelf depth in front of the desk
corner_r  = 28.0    # radius of the desk top corners
rib_top_z = 210.0   # top of the side ribs
inset     = 14.0    # rib web width around the lightening hole

s = math.sin(math.radians(tilt))
c = math.cos(math.radians(tilt))

# ---------------- desk geometry ----------------
yb,  zb  = D - lip_t - shelf, base_t          # front face bottom edge
yb2, zb2 = yb - desk_t*s,     zb - desk_t*c   # back face bottom edge
yt,  zt  = yb - desk_len*s,   zb + desk_len*c # front face top edge
yt2, zt2 = yt - desk_t*s,     zt - desk_t*c   # back face top edge
y_hit    = yb2 - (base_t - zb2)*s/c           # back face meets base top

# ---------------- desk (prints as it is used) ----------------
w2, h2, r = W/2, desk_len/2, corner_r
k = r*math.cos(math.radians(45))                # arc midpoint offset
desk = (cq.Workplane("XZ")
        .moveTo(-w2, -h2)
        .lineTo(w2, -h2)
        .lineTo(w2, h2 - r)
        .threePointArc((w2 - r + k, h2 - r + k), (w2 - r, h2))
        .lineTo(-w2 + r, h2)
        .threePointArc((-w2 + r - k, h2 - r + k), (-w2, h2 - r))
        .close()
        .extrude(desk_t)
        .rotate((0, 0, -desk_len/2), (1, 0, 0), tilt)
        .translate((0, yb, zb + desk_len/2)))

# ---------------- base ----------------
base = (cq.Workplane("XY")
        .box(W, D, base_t, centered=(True, False, False))
        .edges("|Z").fillet(12))

window = (cq.Workplane("XY")
          .box(180.0, 90.0, base_t + 6, centered=(True, True, True))
          .edges("|Z").fillet(10)
          .translate((0, 60.0, base_t/2)))
base = base.cut(window)

# ---------------- front ledge ----------------
slab = (cq.Workplane("XY")
        .box(W + 4, lip_t, lip_h + base_t + 1, centered=(True, False, False))
        .translate((0, D - lip_t, -1)))
lip = (cq.Workplane("XY")
       .box(W, D, lip_h + base_t, centered=(True, False, False))
       .edges("|Z").fillet(12)
       .intersect(slab)
       .faces(">Z").fillet(2.5))

# ---------------- side ribs ----------------
A  = (0.0, base_t)                                          # back bottom
B  = (y_hit, base_t)                                        # front bottom
Cp = (yb2 - ((rib_top_z - zb2)/c)*s, rib_top_z)             # on desk back face
Dp = (yt2*(rib_top_z - base_t)/(zt2 - base_t), rib_top_z)   # on rib back edge


def isect(p1, d1, p2, d2):
    det = d1[0]*d2[1] - d1[1]*d2[0]
    t = ((p2[0]-p1[0])*d2[1] - (p2[1]-p1[1])*d2[0]) / det
    return (p1[0] + t*d1[0], p1[1] + t*d1[1])


dy_b, dz_b = Dp[0]-A[0], Dp[1]-A[1]
nl = math.hypot(dz_b, -dy_b)
nb = (dz_b/nl, -dy_b/nl)                     # back edge normal, pointing inboard

p_bot, d_bot = (0.0, base_t + inset), (1.0, 0.0)
p_hyp, d_hyp = (yb2 - inset*c, zb2 - inset*s), (-s, c)
p_bk,  d_bk  = (A[0] + inset*nb[0], A[1] + inset*nb[1]), (dy_b, dz_b)

H1 = isect(p_bot, d_bot, p_bk, d_bk)
H2 = isect(p_bot, d_bot, p_hyp, d_hyp)
H3 = isect(p_hyp, d_hyp, p_bk, d_bk)


def rib_at(x0):
    outer = (cq.Workplane("YZ").polyline([A, B, Cp, Dp]).close().extrude(rib_t))
    inner = (cq.Workplane("YZ").polyline([H1, H2, H3]).close()
             .extrude(rib_t + 4).translate((-2, 0, 0)))
    return outer.cut(inner).translate((x0, 0, 0))


result = (base.union(lip).union(desk)
          .union(rib_at(-W/2))
          .union(rib_at(W/2 - rib_t))
          .clean())