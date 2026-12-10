import cadquery as cq
import math

# ---------------------------------------------------------------- geometry set-up
tilt = math.radians(20.0)                 # tablet leans back 20 deg from vertical
u = (math.sin(tilt), math.cos(tilt))      # "up along the panel"    (0.342, 0.940)
n = (-math.cos(tilt), math.sin(tilt))     # "forward, toward user"  (-0.940, 0.342)


def along(pt, d):
    return (pt[0] + d * u[0], pt[1] + d * u[1])


def fwd(pt, d):
    return (pt[0] + d * n[0], pt[1] + d * n[1])


A = (0.0, 22.0)        # panel front face / ledge intersection
LEDGE = 16.0           # depth of the shelf the tablet stands on
LIP_T = 5.0            # front lip thickness
LIP_H = 8.0            # front lip height above the ledge
PANEL_T = 14.0         # back panel thickness
PANEL_L = 110.0        # back panel length
BASE_TOP = 10.0        # base plate thickness
W = 220.0              # overall width
BASE_FRONT = -50.0
BASE_BACK = 30.0
EMBED = 5.0            # how far pieces reach into each other (avoid coincident faces)

# ---------------------------------------------------------------- front block + lip
E = fwd(A, LEDGE)                 # outer top edge of the ledge
Lb = fwd(A, LEDGE - LIP_T)        # base of the lip inner face
Et = along(E, LIP_H)              # lip outer top corner
Eti = along(Lb, LIP_H)            # lip inner top corner

Q1 = fwd(along(A, -(A[1] + EMBED) / u[1]), -EMBED)      # buried inside the panel
Q6 = along(E, -(E[1] + EMBED) / u[1])                   # lip face, below the bed

front_pts = [Q1, A, Lb, Eti, Et, Q6]
front = (cq.Workplane("XZ").polyline(front_pts).close()
         .extrude(W).translate((0, W / 2, 0)))

# ---------------------------------------------------------------- inclined back panel
F0 = along(A, -40.0)                       # front face, below the bed
F1 = along(A, PANEL_L)                     # front face, top
bk = (-PANEL_T * n[0], -PANEL_T * n[1])    # vector from front face to back face
F2 = (F1[0] + bk[0], F1[1] + bk[1])
F3 = (F0[0] + bk[0], F0[1] + bk[1])
panel = (cq.Workplane("XZ").polyline([F0, F1, F2, F3]).close()
         .extrude(W).translate((0, W / 2, 0)))

# ---------------------------------------------------------------- base plate
base = (cq.Workplane("XY").box(BASE_BACK - BASE_FRONT, W, BASE_TOP + 4.0)
        .translate(((BASE_BACK + BASE_FRONT) / 2.0, 0, (BASE_TOP - 4.0) / 2.0)))

stand = base.union(front).union(panel).clean()

# trim everything below the build plate
stand = stand.cut(cq.Workplane("XY").box(500, 500, 120).translate((0, 0, -60)))

result = stand