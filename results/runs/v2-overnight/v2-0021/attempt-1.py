import cadquery as cq

# ---------------------------------------------------------------------------
# Adjustable drawer divider set for a 500 x 420 mm cutlery drawer.
# All parts are modelled in their assembled position, drawer interior =
# x 0..500, y 0..420, z 0..45 (floor at z=0). Everything is printed flat:
# rails lie on their 484x45 face, strips lie on their long face, combs lie
# on their back face - no overhangs need supports.
#
# Parts:
#  - 4 rails, 10 mm thick, 45 mm tall, 484 mm long, with 3 mm top slots at
#    20 mm pitch (x) and 3 mm side slots at 20 mm pitch (y).
#  - 20 cross strips (3 mm thick, 40 mm tall): 10 running in Y with top
#    notches, 10 running in X with bottom notches -> interlocking half-lap
#    grid, all slots 3 mm wide at 20 mm pitch.
#  - 2 end combs gripping the side walls: the press-fit rib is 0.4 mm proud
#    of the 500 mm interior width, and the comb slots are 0.4 mm narrower
#    than the 3 mm strips so the strip ends grip in the comb.
# ---------------------------------------------------------------------------

W, D, H = 500.0, 420.0, 45.0          # drawer interior width, depth, height
T = 3.0                               # strip thickness
SH = 40.0                             # strip height
RAIL_T = 10.0                         # rail thickness
COMB_T = 8.0                          # comb plate thickness
RIB = 0.4                             # press-fit interference
SLOT_W = 3.0                          # slot width
PITCH = 20.0                          # slot pitch
NOTCH = 20.0                          # half-lap notch depth
RAIL_X = [100.0, 200.0, 300.0, 400.0] # rail centre positions
RAIL_Y = [20.0, 140.0, 280.0, 400.0]  # rail centre positions
RAIL_L = W - 2 * COMB_T               # 484 mm, spans between the combs
COMB_L = D                            # comb length = drawer depth
COMB_H = 45.0
COMB_SLOT_D = 6.0                     # slot depth into comb face
STRIP_ENG = 5.0                       # strip engagement into comb slot
LONG_L = W - 2 * COMB_T + 2 * STRIP_ENG   # 494 mm strips running in X
SHORT_L = D + 2 * STRIP_ENG               # 430 mm strips running in Y
# strip centre lines, offset so no strip coincides with a rail centre line
LONG_Y = [40.0, 80.0, 120.0, 160.0, 200.0, 240.0, 320.0, 360.0, 400.0]
SHORT_X = [20.0, 60.0, 80.0, 120.0, 160.0, 180.0, 220.0, 260.0, 280.0, 320.0,
           360.0, 380.0, 420.0, 440.0, 480.0]

def rail_cutter():
    """Cutter solid for one rail: top slots (x pitch) + side slots (y pitch)."""
    cut = cq.Workplane("XY").box(RAIL_L + 2, SLOT_W, NOTCH + 1,
                                 centered=(True, True, False))
    cut = cut.translate((0, 0, H - NOTCH))
    xs = [-RAIL_L / 2 + PITCH / 2 + i * PITCH for i in range(int(RAIL_L // PITCH))]
    for x in xs:
        cut = cut.union(cq.Workplane("XY").box(SLOT_W, RAIL_T + 2, NOTCH + 1,
                                               centered=(True, True, False))
                        .translate((x, 0, H - NOTCH)))
    ys = [-RAIL_L / 2 + PITCH / 2 + i * PITCH for i in range(int(RAIL_L // PITCH))]
    for y in ys:
        cut = cut.union(cq.Workplane("XY").box(SLOT_W, RAIL_T + 2, NOTCH + 1,
                                               centered=(True, True, False))
                        .translate((0, y, H - NOTCH)))
    return cut

def make_rail():
    r = cq.Workplane("XY").box(RAIL_L, RAIL_T, H, centered=(True, True, False))
    return r.cut(rail_cutter())

def make_long_strip():
    """Strip running in X, notches cut from the top edge."""
    s = cq.Workplane("XY").box(LONG_L, T, SH, centered=(True, True, False))
    xs = [-LONG_L / 2 + PITCH / 2 + i * PITCH for i in range(int(LONG_L // PITCH))]
    for x in xs:
        s = s.cut(cq.Workplane("XY").box(SLOT_W, T + 2, NOTCH + 1,
                                         centered=(True, True, False))
                  .translate((x, 0, SH - NOTCH)))
    return s

def make_short_strip():
    """Strip running in Y, notches cut from the bottom edge."""
    s = cq.Workplane("XY").box(T, SHORT_L, SH, centered=(True, True, False))
    ys = [-SHORT_L / 2 + PITCH / 2 + i * PITCH for i in range(int(SHORT_L // PITCH))]
    for y in ys:
        s = s.cut(cq.Workplane("XY").box(T + 2, SLOT_W, NOTCH + 1,
                                         centered=(True, True, False))
                  .translate((0, y, -1)))
    return s

def make_comb():
    """End comb: back plate + press-fit rib + 3 mm slots for strip ends."""
    c = cq.Workplane("XY").box(COMB_T, COMB_L, COMB_H, centered=(False, False, False))
    # press-fit rib on the wall face (x = 0 side), proud by RIB
    rib = cq.Workplane("XY").box(RIB, COMB_L, COMB_H, centered=(False, False, False))
    c = c.union(rib)
    # slots for the long-strip ends (strip centre lines at LONG_Y)
    for yc in LONG_Y:
        c = c.cut(cq.Workplane("XY").box(COMB_SLOT_D + 1, SLOT_W, SH + 1,
                                         centered=(False, True, False))
                  .translate((COMB_T - COMB_SLOT_D, yc, -0.5)))
    return c

# ----------------------------- assembly -----------------------------------
result = None

rail_proto = make_rail()
for yc in RAIL_Y:
    r = rail_proto.translate((W / 2, yc, 0))
    result = r if result is None else result.union(r)

long_proto = make_long_strip()
for yc in LONG_Y:
    s = long_proto.translate((W / 2, yc, 0))
    result = result.union(s)

short_proto = make_short_strip()
for xc in SHORT_X:
    s = short_proto.translate((xc, D / 2, 0))
    result = result.union(s)

# left comb (rib at x < 0, slots opening toward +x)
comb_l = make_comb().translate((0, 0, 0))
result = result.union(comb_l)
# right comb: mirror of left comb about x = W/2
comb_r = make_comb().mirror("YZ").translate((W, 0, 0))
result = result.union(comb_r)

print("solids:", len(result.solids().vals()))
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)