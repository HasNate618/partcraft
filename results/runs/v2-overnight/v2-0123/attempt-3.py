import cadquery as cq

FL, FT = 140.0, 5.0
SQ = 100.0
BP = 120.0
BH = 4.5
WALL = 2.0

def loft_sq_to_circ(z0, h, sq, d):
    return (cq.Workplane("XY").workplane(offset=z0)
            .rect(sq, sq).workplane(offset=h).circle(d / 2.0).loft(ruled=True))

def loft_circ(z0, h, d1, d2):
    return (cq.Workplane("XY").workplane(offset=z0)
            .circle(d1 / 2.0).workplane(offset=h).circle(d2 / 2.0).loft(ruled=True))

def cyl(z0, h, d):
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2.0).extrude(h)

flange = cq.Workplane("XY").box(FL, FL, FT, centered=(True, True, False))
stepA = loft_sq_to_circ(FT, 12, SQ, 92)
colA  = cyl(FT + 12, 5, 92)
stepB = loft_circ(FT + 17, 12, 92, 80)
colB  = cyl(FT + 29, 5, 80)
stepC = loft_circ(FT + 34, 12, 80, 70)
spigot = cyl(FT + 46, 20, 70)

print("stepA solids:", len(stepA.solids().vals()))
print("stepA valid:", stepA.val().isValid())

outer = (flange.union(stepA).union(colA).union(stepB)
         .union(colB).union(stepC).union(spigot))
print("outer solids:", len(outer.solids().vals()))

fl_hole = (cq.Workplane("XY").box(SQ, SQ, FT + 1, centered=(True, True, False))
           .translate((0, 0, -1)))
iA = loft_sq_to_circ(FT, 12, SQ - 2 * WALL, 92 - 2 * WALL)
iB = cyl(FT + 12, 5, 92 - 2 * WALL)
iC = loft_circ(FT + 17, 12, 92 - 2 * WALL, 80 - 2 * WALL)
iD = cyl(FT + 29, 5, 80 - 2 * WALL)
iE = loft_circ(FT + 34, 12, 80 - 2 * WALL, 70 - 2 * WALL)
iF = cyl(FT + 46, 22, 70 - 2 * WALL)

inner = (fl_hole.union(iA).union(iB).union(iC)
         .union(iD).union(iE).union(iF))
print("inner solids:", len(inner.solids().vals()))

result = outer.cut(inner)
print("after cut solids:", len(result.solids().vals()))

holes = (cq.Workplane("XY")
         .pushPoints([(BP/2, BP/2), (-BP/2, BP/2), (BP/2, -BP/2), (-BP/2, -BP/2)])
         .circle(BH / 2.0).extrude(FT + 2).translate((0, 0, -1)))
result = result.cut(holes)
print("final solids:", len(result.solids().vals()))