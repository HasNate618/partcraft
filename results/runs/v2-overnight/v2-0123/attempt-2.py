import cadquery as cq

# Stepped square-to-round reducer for bolting round duct onto an inline fan.
# Assumed real-world dimensions (typical 4" / 100 mm inline fan):
#   square fan outlet opening : 100 x 100 mm
#   bolt pattern              : 120 x 120 mm, 4 x M4 clearance holes (4.5 mm)
#   flange                    : 140 x 140 x 5 mm
#   round duct spigot         : 70 mm OD x 20 mm long (duct slides over it)
#   wall thickness            : 2 mm
# The transition is "stepped": square->round step, then three conical steps
# separated by short straight collars.

FL, FT = 140.0, 5.0     # flange size / thickness
SQ = 100.0              # square opening
BP = 120.0              # bolt pattern spacing
BH = 4.5                # bolt hole diameter
WALL = 2.0

def loft_sq_to_circ(z0, h, sq, d):
    return (cq.Workplane("XY").workplane(offset=z0)
            .rect(sq, sq).workplane(offset=h).circle(d / 2.0).loft(ruled=True))

def loft_circ(z0, h, d1, d2):
    return (cq.Workplane("XY").workplane(offset=z0)
            .circle(d1 / 2.0).workplane(offset=h).circle(d2 / 2.0).loft(ruled=True))

def cyl(z0, h, d):
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2.0).extrude(h)

# ---- outer body ----
flange = cq.Workplane("XY").box(FL, FL, FT, centered=(True, True, False))
stepA = loft_sq_to_circ(FT, 12, SQ, 92)        # square 100 -> round 92
colA  = cyl(FT + 12, 5, 92)
stepB = loft_circ(FT + 17, 12, 92, 80)
colB  = cyl(FT + 29, 5, 80)
stepC = loft_circ(FT + 34, 12, 80, 70)
spigot = cyl(FT + 46, 20, 70)                  # round duct spigot, 20 mm

outer = (flange.union(stepA).union(colA).union(stepB)
         .union(colB).union(stepC).union(spigot))

# ---- inner passage (cut) ----
fl_hole = (cq.Workplane("XY").box(SQ, SQ, FT + 1, centered=(True, True, False))
           .translate((0, 0, -1)))  # z = -1 .. 5, stops at flange top face
iA = loft_sq_to_circ(FT, 12, SQ - 2 * WALL, 92 - 2 * WALL)
iB = cyl(FT + 12, 5, 92 - 2 * WALL)
iC = loft_circ(FT + 17, 12, 92 - 2 * WALL, 80 - 2 * WALL)
iD = cyl(FT + 29, 5, 80 - 2 * WALL)
iE = loft_circ(FT + 34, 12, 80 - 2 * WALL, 70 - 2 * WALL)
iF = cyl(FT + 46, 22, 70 - 2 * WALL)           # runs 2 mm past the open end

inner = (fl_hole.union(iA).union(iB).union(iC)
         .union(iD).union(iE).union(iF))

result = outer.cut(inner)

# ---- bolt holes ----
holes = (cq.Workplane("XY")
         .pushPoints([(BP/2, BP/2), (-BP/2, BP/2), (BP/2, -BP/2), (-BP/2, -BP/2)])
         .circle(BH / 2.0).extrude(FT + 2).translate((0, 0, -1)))
result = result.cut(holes)

print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)