import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BW, BL, BT = 26.0, 62.0, 4.0          # base plate width / length / thickness
LW = 26.0                              # lid plate width (same as base)
LL, LT = 26.0, 4.0                     # lid length / thickness
POST_D = 4.6                           # post diameter (fits common key holes)
POST_H = 18.0                          # post height above base top
POST_X = 50.0                          # post centre: 12 mm from base end
FILM_L = 18.0                          # strap length between base and lid
FILM_W = 20.0                          # strap width
FILM_T = 0.7                           # strap thickness
COLLET_OD = 9.0                        # lid collet sleeve outer dia
COLLET_ID = 4.4                        # collet bore (grip on 4.6 post)
COLLET_H = 8.0                         # collet sleeve length

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .rect(BL, BW)
    .vertices()
    .fillet(4.0)
    .extrude(BT)
)
post = (
    cq.Workplane("XY", origin=(POST_X, BW / 2, BT))
    .circle(POST_D / 2)
    .extrude(POST_H)
)
# lead-in chamfer on post tip
post = post.faces(">Z").workplane(origin=(POST_X, BW / 2, 0)).circle(POST_D / 2).workplane(
    offset=-(POST_H)).circle(POST_D / 2 - 0.6).loft()
post = (
    cq.Workplane("XY", origin=(POST_X, BW / 2, BT))
    .circle(POST_D / 2)
    .extrude(POST_H - 1.2)
    .faces(">Z")
    .workplane(origin=(POST_X, BW / 2, 0))
    .circle(POST_D / 2)
    .workplane(offset=-1.2)
    .circle(POST_D / 2 - 0.6)
    .loft()
)

# ---------------- strap (flat ribbon between the two plates) ----------------
film = (
    cq.Workplane("XY", origin=(BL, BW / 2 - FILM_W / 2, 0))
    .rect(FILM_L, FILM_W)
    .extrude(FILM_T)
)
# stress-relief blend where strap meets the plates
for xx in (BL, BL + FILM_L):
    d = 1.0 if xx == BL else -1.0
    w = cq.Workplane("YZ", origin=(xx, BW / 2, 0)).moveTo(0, FILM_T)
    # triangular gussets either side of the strap root
    for sgn in (-1, 1):
        gus = (
            cq.Workplane("XY", origin=(xx + (0 if d > 0 else -3.0), BW / 2 + sgn * FILM_W / 2 - (0.001), 0))
            .polyline([(0, 0), (3.0, 0), (3.0 if d > 0 else 0.0, 0)])
        )
# simple fillet approach: taper the strap top surface into the plates
taper = (
    cq.Workplane("XZ", origin=(BL - 3.0, BW / 2, 0))
    .polyline([(0, BT), (3.0, FILM_T), (FILM_L - 3.0 + 3.0, FILM_T)])
    .close()
    .extrude(FILM_W / 2, both=True)
    .translate((0, 0, 0))
)
taper2 = (
    cq.Workplane("XZ", origin=(BL + FILM_L - 3.0, BW / 2, 0))
    .polyline([(0, FILM_T), (3.0, FILM_T), (3.0, BT)])
    .close()
    .extrude(FILM_W / 2, both=True)
)
strap = film.union(taper).union(taper2)

# ---------------- lid with collet sleeve ----------------
lid = (
    cq.Workplane("XY", origin=(BL + FILM_L, 0, 0))
    .rect(LL, LW)
    .vertices()
    .fillet(4.0)
    .extrude(LT)
)
lid_c = (BL + FILM_L + LL / 2, LW / 2)          # lid centre
collet = (
    cq.Workplane("XY", origin=(lid_c[0], lid_c[1], -COLLET_H))
    .circle(COLLET_OD / 2)
    .circle(COLLET_ID / 2)
    .extrude(COLLET_H)
)
lid = lid.union(collet)
# grip slits in the collet
for ang in (0, 90, 180, 270):
    a = math.radians(ang)
    slit = (
        cq.Workplane("XY", origin=(lid_c[0], lid_c[1], -COLLET_H - 0.5))
        .rect(COLLET_OD - COLLET_ID + 0.5, 1.2)
        .extrude(COLLET_H + 0.4)
        .rotate((lid_c[0], lid_c[1], 0), (lid_c[0], lid_c[1], 1), ang)
        .translate((math.cos(a) * (COLLET_ID / 2 + (COLLET_OD - COLLET_ID) / 4), 
                    math.sin(a) * (COLLET_ID / 2 + (COLLET_OD - COLLET_ID) / 4), 0))
    )
    lid = lid.cut(slit)
# lid centre hole through plate
lid = lid.cut(
    cq.Workplane("XY", origin=(lid_c[0], lid_c[1], -COLLET_H - 1))
    .circle(COLLET_ID / 2)
    .extrude(COLLET_H + LT + 2)
)

# ---------------- assemble ----------------
result = base.union(post).union(strap).union(lid)
result = result.clean()

print(result.val().Volume())
print(len(result.solids().vals()))