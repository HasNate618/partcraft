import cadquery as cq
from cadquery import Vector

# ---------------------------------------------------------------------------
# Adjustable drawer divider set for a 500 x 420 mm cutlery drawer.
# Drawer interior: x 0..500, y 0..420, floor z=0, walls 45 mm tall.
# Everything prints flat without supports:
#   rails  -> lie on their 484 x 45 face
#   strips -> lie on their long flat face
#   combs  -> lie on their back face
#
#  - 4 rails: 10 mm thick, 45 mm tall, 484 mm long, 3 mm top slots at
#    20 mm pitch that receive the cross strips.
#  - 8 long strips (run in X) with top notches + 15 short strips (run in Y)
#    with bottom notches: interlocking half-lap cross-grid, all slots 3 mm
#    wide at 20 mm pitch.
#  - 2 end combs grip the side walls: press-fit rib stands 0.4 mm proud of
#    the 500 mm interior width, and the comb slots are 0.4 mm narrower than
#    the 3 mm strip ends so the strips grip in the comb.
# ---------------------------------------------------------------------------

W, D, H = 500.0, 420.0, 45.0
T = 3.0                                # strip thickness
SH = 40.0                              # strip height
RAIL_T = 10.0
COMB_T = 8.0
RIB = 0.4                              # press-fit interference
SLOT_W = 3.0
PITCH = 20.0
NOTCH = 20.0                           # half-lap notch depth
RAIL_Y = [20.0, 140.0, 280.0, 400.0]
RAIL_L = W - 2 * COMB_T                # 484 mm
COMB_L = D
COMB_H = 45.0
COMB_SLOT_D = 6.0
STRIP_ENG = 5.0
LONG_L = W - 2 * COMB_T + 2 * STRIP_ENG        # 494 mm
SHORT_L = D                                 # 420 mm, ends flush with walls
LONG_Y = [40.0, 80.0, 120.0, 160.0, 200.0, 240.0, 320.0, 360.0]
SHORT_X = [20.0, 60.0, 80.0, 120.0, 160.0, 180.0, 220.0, 260.0, 280.0,
           320.0, 360.0, 380.0, 420.0, 440.0, 480.0]

def box(x0, y0, z0, dx, dy, dz):
    return cq.Solid.makeBox(dx, dy, dz, Vector(x0, y0, z0))

# slot centre lines on the global 20 mm grid: x/y = 20, 40, ... 480/400
grid_x = [20.0 + PITCH * i for i in range(int(W // PITCH))]        # 20..480
grid_y = [20.0 + PITCH * i for i in range(int(D // PITCH))]        # 20..400

# ------------------------------- rails ------------------------------------
def make_rail():
    base = box(-RAIL_L / 2, -RAIL_T / 2, 0, RAIL_L, RAIL_T, H)
    cutters = [box(x - SLOT_W / 2, -(RAIL_T + 2) / 2, H - NOTCH,
                   SLOT_W, RAIL_T + 2, NOTCH + 1)
               for x in grid_x]
    return base.cut(cq.Compound.makeCompound(cutters))

# ------------------------------- strips -----------------------------------
def make_long_strip():
    """Runs in X, notches cut from the top edge."""
    base = box(-LONG_L / 2, -T / 2, 0, LONG_L, T, SH)
    cutters = [box(x - SLOT_W / 2, -(T + 2) / 2, SH - NOTCH,
                   SLOT_W, T + 2, NOTCH + 1)
               for x in grid_x]
    return base.cut(cq.Compound.makeCompound(cutters))

def make_short_strip():
    """Runs in Y, notches cut from the bottom edge."""
    base = box(-T / 2, -SHORT_L / 2, 0, T, SHORT_L, SH)
    cutters = [box(-(T + 2) / 2, y - SLOT_W / 2, -1,
                   T + 2, SLOT_W, NOTCH + 1)
               for y in grid_y]
    return base.cut(cq.Compound.makeCompound(cutters))

# ------------------------------- combs ------------------------------------
def make_comb():
    """Left end comb: plate x 0..COMB_T, rib x -RIB..0, slots open toward +x."""
    base = box(0, 0, 0, COMB_T, COMB_L, COMB_H)
    rib = box(-RIB, 0, 0, RIB, COMB_L, COMB_H)
    body = base.fuse(rib)
    cutters = [box(COMB_T - COMB_SLOT_D, yc - (SLOT_W - RIB) / 2, -0.5,
                   COMB_SLOT_D + 1, SLOT_W - RIB, SH + 1)
               for yc in LONG_Y]
    return body.cut(cq.Compound.makeCompound(cutters))

# ------------------------------ assembly ----------------------------------
parts = []

rail = make_rail()
for yc in RAIL_Y:
    parts.append(rail.translate(Vector(W / 2, yc, 0)))

long_strip = make_long_strip()
for yc in LONG_Y:
    parts.append(long_strip.translate(Vector(W / 2, yc, 0)))

short_strip = make_short_strip()
for xc in SHORT_X:
    parts.append(short_strip.translate(Vector(xc, D / 2, 0)))

comb = make_comb()
parts.append(comb)
parts.append(comb.mirror("YZ").translate(Vector(W, 0, 0)))

fused = parts[0].fuse(*parts[1:]).clean()
result = cq.Workplane("XY").newObject([fused])

print("solids:", len(result.solids().vals()))
bb = result.val().BoundingBox()
print("bbox:", bb.xlen, bb.ylen, bb.zlen)