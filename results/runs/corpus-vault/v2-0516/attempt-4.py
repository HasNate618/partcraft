import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W, D, H = 130.0, 122.0, 12.0      # base width / depth / thickness
LIP_T, LIP_H = 12.0, 34.0         # front lip thickness / height
CHAN = 10.0                       # tablet channel width (fits tablet + case)
LEAN = 15.0                       # tablet lean-back from vertical (deg)
SUP_H, SUP_T = 100.0, 9.0         # back-rest height above base / thickness
R_CORNER, R_TOP, R_IN = 8.0, 3.0, 2.0
POCK, RIB, POCK_D, COLS, ROWS = 20.0, 3.0, 6.0, 5, 5   # ballast pockets

s = math.sin(math.radians(LEAN))
c = math.cos(math.radians(LEAN))
t = s / c

y_lip_in = -D / 2 + LIP_T              # inner face of the front lip
y_sup_f = y_lip_in + CHAN              # back-rest plane at the base top
y_sup_b = y_sup_f + SUP_T / c          # back-rest rear plane at the base top
z_top = H + SUP_H

# ---------------- side profile (local x = Y, local y = Z) ----------------
# sharp corners are pre-rounded with tangent arcs so no 3D fillet is needed
A  = (-D / 2, 0.0)                     # front bottom
B  = ( D / 2, 0.0)                     # rear bottom
C  = ( D / 2, H)                       # rear top of base
Dp = (y_sup_b + SUP_H * t, z_top)      # back-rest top, rear
Ep = (y_sup_f + SUP_H * t, z_top)      # back-rest top, front
Fp = (y_sup_f, H)                      # back-rest meets base
Gp = (y_lip_in, H)                     # lip meets base
Hp = (y_lip_in, LIP_H)                 # lip top, inside
Ip = (-D / 2, LIP_H)                   # lip top, front

prof = (cq.Workplane("YZ")
        .moveTo(*A)
        .lineTo(*B).lineTo(*C)
        .lineTo(-27.07617, 12.0)                         # along the base top
        .threePointArc((-28.66287, 12.78248), (-29.00811, 14.51785))
        .lineTo(-3.89967, 108.22354)                     # up the back-rest rear face
        .threePointArc((-4.41740, 110.82622), (-6.79739, 112.0))
        .lineTo(-9.90319, 112.0)                         # flat top of back-rest
        .threePointArc((-11.72948, 111.38006), (-12.80082, 109.77653))
        .lineTo(-38.60280, 13.48236)                     # down the tablet face
        .threePointArc((-39.31713, 12.41330), (-40.53465, 12.0))
        .lineTo(-47.0, 12.0)                             # channel floor
        .threePointArc((-48.41421, 12.58579), (-49.0, 14.0))
        .lineTo(-49.0, 31.0)                             # up the lip inner face
        .threePointArc((-49.87868, 33.12132), (-52.0, 34.0))
        .lineTo(-58.0, 34.0)                             # lip top
        .threePointArc((-60.12132, 33.12132), (-61.0, 31.0))
        .lineTo(*A)
        .close())

stand = prof.extrude(W).translate((-W / 2, 0, 0))

# rounded vertical corners (plan view) via intersection with a rounded prism
plan = (cq.Workplane("XY").rect(W, D).extrude(z_top + 5)
        .edges("|Z").fillet(R_CORNER))
stand = stand.intersect(plan)

# ballast pockets in the underside: fill with coins / M8 washers, tape over
pitch = POCK + RIB
cells = [((i - (COLS - 1) / 2.0) * pitch, (j - (ROWS - 1) / 2.0) * pitch)
         for i in range(COLS) for j in range(ROWS)]
pockets = (cq.Workplane("XY", origin=(0, 0, -1))
           .pushPoints(cells).rect(POCK, POCK)
           .extrude(POCK_D + 1))
stand = stand.cut(pockets)

# cable notch through the lip + shallow relief in the channel floor for the plug
stand = stand.cut(cq.Workplane("XY").box(16, 30, 24, centered=(True, True, False))
                  .translate((0, -D / 2, 18)))
stand = stand.cut(cq.Workplane("XY").box(20, 12, 3, centered=(True, True, False))
                  .translate((0, -44, 9)))

result = stand