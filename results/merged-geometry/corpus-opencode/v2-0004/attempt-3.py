import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L_TOTAL   = 110.0   # overall length along travel direction (X)
L_RAMP    = 80.0    # horizontal run of the sloped section
H         = 12.0    # lift height (clears a rug edge)
W         = 190.0   # width across travel direction (Y) - spans the drive wheels
NOSE_H    = 1.0     # nominal leading-edge height
R_CREST   = 6.0     # smooth crest blend into the flat top
R_NOSE    = 0.6     # rounded nose
CHAM_BACK = 2.0     # chamfer on the back top edge

# ---- slope line: through A=(0, NOSE_H) and B=(L_RAMP, H) ----
ax, az = 0.0, NOSE_H
dxs, dzs = L_RAMP - ax, H - az
dl = math.hypot(dxs, dzs)
ux, uz = dxs / dl, dzs / dl          # unit vector up the slope
nx, nz = uz, -ux                     # normal pointing down into the material


def arc_mid(p1, p2, c):
    """Midpoint of the minor arc p1->p2 about centre c (all in local 2D)."""
    v1 = (p1[0] - c[0], p1[1] - c[1])
    v2 = (p2[0] - c[0], p2[1] - c[1])
    l1 = math.hypot(*v1)
    l2 = math.hypot(*v2)
    s = (v1[0] / l1 + v2[0] / l2, v1[1] / l1 + v2[1] / l2)
    ls = math.hypot(*s)
    return (c[0] + l1 * s[0] / ls, c[1] + l1 * s[1] / ls)


# ---- crest blend: tangent to z=H and to the slope line ----
tc = (H - R_CREST - az - R_CREST * nz) / uz
C_crest = (ax + ux * tc + R_CREST * nx, H - R_CREST)
P_top = (C_crest[0], H)
P_slope_top = (C_crest[0] - R_CREST * nx, C_crest[1] - R_CREST * nz)

# ---- nose blend: tangent to x=0 face and to the slope line ----
tn = (R_NOSE - ax - R_NOSE * nx) / ux
C_nose = (R_NOSE, az + uz * tn + R_NOSE * nz)
P_front = (0.0, C_nose[1])
P_slope_bot = (C_nose[0] - R_NOSE * nx, C_nose[1] - R_NOSE * nz)

# ---------------- profile in the XZ plane ----------------
profile = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(L_TOTAL, 0.0)                       # flat bottom
    .lineTo(L_TOTAL, H - CHAM_BACK)             # back face
    .lineTo(L_TOTAL - CHAM_BACK, H)             # back-top chamfer
    .lineTo(P_top[0], P_top[1])                 # flat landing top
    .threePointArc(arc_mid(P_top, P_slope_top, C_crest), P_slope_top)
    .lineTo(P_slope_bot[0], P_slope_bot[1])     # the ramp itself
    .threePointArc(arc_mid(P_slope_bot, P_front, C_nose), P_front)
    .lineTo(0.0, 0.0)                           # tiny front face back to the floor
    .wire()
)

ramp = profile.extrude(W).translate((0.0, W / 2.0, 0.0))

# ---------------- sub-feature: shallow anti-slip pad recesses underneath ----
for xp in (62.0, 96.0):
    for yp in (-50.0, 50.0):
        pad = (
            cq.Workplane("XY")
            .workplane(offset=-0.5)
            .center(xp, yp)
            .circle(11.0)
            .extrude(1.3)
        )
        ramp = ramp.cut(pad)

result = ramp