import cadquery as cq
import math

# ---- parameters -------------------------------------------------------------
tilt   = 65.0          # backrest angle measured from horizontal (deg)
a      = math.radians(tilt)
dy, dz = math.cos(a), math.sin(a)     # up-slope direction in (Y,Z)
ny, nz = -math.sin(a), math.cos(a)    # normal to slope, pointing front/up

W    = 100.0           # overall width (X)
BD   = 100.0           # base depth (Y)
BH   = 8.0             # base slab thickness
BLK  = 20.0            # height of the raised front block (phone hooks here)
F0   = (40.0, BLK)     # phone-contact corner: front face bottom of backrest
T    = 8.0             # backrest plate thickness
L    = 105.0           # backrest length along the slope

# ---- profile points in the YZ plane ----------------------------------------
bb      = (F0[0] - T*ny, F0[1] - T*nz)         # foot of the backrest back face
t_cross = (BLK - bb[1]) / dz                    # where back face meets z=BLK
P4 = (bb[0] + dy*t_cross, BLK)
P5 = (bb[0] + dy*L, bb[1] + dz*L)               # back-face top edge
P6 = (F0[0] + dy*L, F0[1] + dz*L)               # front-face top edge

pts = [(0.0, 0.0), (BD, 0.0), (BD, BLK), P4, P5, P6,
       F0, (F0[0], BH), (0.0, BH)]

body = cq.Workplane("YZ").polyline(pts).close().extrude(W/2.0, both=True)

# ---- soft edges -------------------------------------------------------------
body = body.faces(">Z").edges().fillet(3.0)

# ---- cable groove down the base top, open at the front edge ----------------
groove = (cq.Workplane("XY").workplane(offset=BH-3.0)
          .center(0.0, 18.0)
          .box(9.0, 40.0, 3.2, centered=(True, True, False)))
body = body.cut(groove)

# ---- shallow tray floor lightening cut at the rear (watch / earbuds) -------
rear_pocket = (cq.Workplane("XY").workplane(offset=BLK-2.0)
               .center(0.0, 78.0)
               .box(70.0, 40.0, 2.4, centered=(True, True, False)))
body = body.cut(rear_pocket)

result = body