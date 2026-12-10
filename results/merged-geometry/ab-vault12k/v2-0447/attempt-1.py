import cadquery as cq
from math import cos, sin, radians

TILT = 30.0
c, s = cos(radians(TILT)), sin(radians(TILT))

BASE_DIA, BASE_H = 90.0, 8.0
CRADLE_W, CRADLE_T = 58.0, 14.0
CRADLE_L = 47.0 / c                  # 54.27 -> top of cradle reaches z = 55
TY = 13.0
TZ = BASE_H - (CRADLE_T / 2.0) * s   # 4.5 -> front bottom edge rests on base top

WALL = 6.0
POCKET_W = CRADLE_W - 2 * WALL       # 46 (holds the 45 wide watch body)
POCKET_L = CRADLE_L - 2 * WALL       # 42.27 (watch is 38 long, rests on 6 mm lip)
POCKET_DEPTH = 4.0
SLOT_W, SLOT_L = 12.0, 34.0          # charger puck slot, centred in pocket floor

def cradle_box(x0, x1, y0, y1, z0, z1):
    """Box built in the cradle's local frame, then tilted 30 deg and placed."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(False, False, False))
            .translate((x0, y0, z0))
            .rotate((0, 0, 0), (1, 0, 0), TILT)
            .translate((0, TY, TZ)))

# tilted cradle slab
body = cradle_box(-CRADLE_W/2, CRADLE_W/2,
                  -CRADLE_T/2, CRADLE_T/2,
                  0.0, CRADLE_L)

# watch pocket in the front face (6 mm walls all round, 4 mm deep)
pocket = cradle_box(-POCKET_W/2, POCKET_W/2,
                    CRADLE_T/2 - POCKET_DEPTH, CRADLE_T/2 + 2.0,
                    WALL, CRADLE_L - WALL)

# 12 mm puck slot through the pocket floor, continued down into the base
slot = cradle_box(-SLOT_W/2, SLOT_W/2,
                  -20.0, CRADLE_T/2 - POCKET_DEPTH + 1.0,
                  CRADLE_L/2 - SLOT_L/2, CRADLE_L/2 + SLOT_L/2)

# 90 dia x 8 base
base = cq.Workplane("XY").circle(BASE_DIA/2).extrude(BASE_H)

# 25 mm dia cable channel in the underside
recess = cq.Workplane("XY").circle(12.5).extrude(6).translate((0, 0, -1))

# cable exit groove from the channel out to the back edge
groove = (cq.Workplane("XY").box(10, 46, 6, centered=(True, False, False))
          .translate((0, -46, -1)))

result = base.union(body).cut(pocket).cut(slot).cut(recess).cut(groove)