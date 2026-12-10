import cadquery as cq
import math

TILT = 15.0
t = math.tan(math.radians(TILT))

W       = 250.0     # overall width  (X)
DEPTH   = 52.0      # base depth     (Y)
BASE_H  = 8.0
LIP_H   = 30.0
TOWER_H = 48.0
POCK_F  = 10.0      # pocket front face at floor level
POCK_W  = 15.5      # pocket width (console is 13.9 thick)
POCK_B  = POCK_F + POCK_W
POCK_L  = 241.0     # pocket length -> 1mm side clearance for 239mm console
TOWER_X = 95.0      # inner face of rear support towers
TOP     = 120.0

def blk(w, d, h, cx, cy, cz):
    return cq.Workplane("XY").box(w, d, h).translate((cx, cy, cz))

# ---- base slab + full-height body block -------------------------------
base = blk(W, DEPTH, BASE_H, 0, DEPTH/2.0, BASE_H/2.0)
body = blk(W, DEPTH, TOWER_H-BASE_H, 0, DEPTH/2.0, (TOWER_H+BASE_H)/2.0)
s = base.union(body)

# ---- open the back between the two support towers ---------------------
s = s.cut(blk(2*TOWER_X, 60.0, 52.0, 0, 17.0+30.0, 8.0+26.0))

# ---- chop the lip top and the tower tops ------------------------------
s = s.cut(blk(W, 30.0, 60.0, 0, 2.0, LIP_H+30.0))            # Y -13..17 above Z=30
s = s.cut(blk(W+10, DEPTH+20, 60.0, 0, DEPTH/2.0, TOWER_H+30.0))

# ---- rounded outer corners -------------------------------------------
s = (s.edges("|Z")
      .filter(lambda e: abs(e.Center().x) > W/2.0 - 1.0)
      .fillet(4.0))

# ---- tilted pocket for the console -----------------------------------
def yf(z):
    return POCK_F + t*(z-BASE_H)
def yb(z):
    return POCK_B + t*(z-BASE_H)

pocket = (cq.Workplane("YZ")
          .polyline([(yf(BASE_H), BASE_H), (yb(BASE_H), BASE_H),
                     (yb(TOP), TOP), (yf(TOP), TOP)])
          .close()
          .extrude(POCK_L/2.0, both=True))
s = s.cut(pocket)

# ---- USB-C cable relief: through floor + channel out the back ---------
s = s.cut(blk(14.0, 12.0, 20.0, 0, 18.0, 0))     # under the console's port
s = s.cut(blk(9.0, 40.0, 20.0, 0, 44.0, 0))      # channel to rear face

result = s