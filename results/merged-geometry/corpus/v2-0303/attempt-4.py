import cadquery as cq

# ---------------- parameters (mm) ----------------
# Print/use orientation: x = width, y = out from wall, z = up (bed at z=0)
W, H, BT   = 200.0, 220.0, 6.0     # width, back plate height, back plate thickness
FRONT      = 72.0                  # tray front face (y)
FLOOR_T    = 7.0                   # tray floor thickness
WALL_T     = 6.0                   # tray wall thickness
LIP_H      = 42.0                  # tray wall height (35 above floor)
R_OUT, R_IN = 10.0, 4.0            # outer / inner plan radii
PROF_D     = 75.0                  # tray wall profile depth (3 mm buried in plate)
SHIFT      = FRONT - PROF_D / 2.0  # = 34.5

# ---------------- back plate ----------------
plate = (cq.Workplane("XY")
         .box(W, BT, H, centered=(True, True, False))
         .translate((0, BT / 2.0, 0))
         .edges("|Y and >Z").fillet(R_OUT))

# ---------------- tray floor ----------------
floor = (cq.Workplane("XY")
         .box(W, FRONT, FLOOR_T, centered=(True, True, False))
         .translate((0, FRONT / 2.0, 0))
         .edges("|Z and >Y").fillet(R_OUT))

# ---------------- tray walls (U-shaped, open at the wall) ----------------
ring = (cq.Workplane("XY")
        .rect(W, PROF_D).extrude(LIP_H).edges("|Z").fillet(R_OUT)
        .cut(cq.Workplane("XY")
             .rect(W - 2 * WALL_T, PROF_D - 2 * WALL_T).extrude(LIP_H)
             .edges("|Z").fillet(R_IN))
        .cut(cq.Workplane("XY")
             .box(W + 10, 11, LIP_H + 10, centered=(True, True, False))
             .translate((0, -PROF_D / 2.0 + 0.5, -5)))
        .translate((0, SHIFT, 0)))

# ---------------- key hooks (45 deg undersides, self supporting) ----------------
HP = [(2, 126), (34, 158), (34, 172), (27, 172), (27, 161), (2, 141)]

def hook(xc):
    return (cq.Workplane("YZ").polyline(HP).close()
            .extrude(8, both=True)
            .translate((xc, 0, 0)))

# ---------------- assembly ----------------
result = plate.union(floor).union(ring)
for xc in ():  # hooks disabled for diagnosis
    result = result.union(hook(xc))

# ---------------- keyhole wall mounts ----------------
def keyhole(xc):
    bore = cq.Solid.makeCylinder(4.6, 14, cq.Vector(xc, -4, 200), cq.Vector(0, 1, 0))
    return bore

for xc in (-70.0, 70.0):
    result = result.cut(keyhole(xc))

result = result.clean()

print("solids:", result.solids().size())
bb = result.val().BoundingBox()
print("bbox:", bb.xlen, bb.ylen, bb.zlen)