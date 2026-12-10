import cadquery as cq

# ---------------- parameters (mm) ----------------
peg_d       = 5.5    # fits the ~6 mm centre hole of Class 15 bobbins
peg_h       = 15.0   # bobbin is ~11 mm tall -> 4 mm of peg above it
base_t      = 4.0
pitch       = 26.0   # bobbin dia ~20.5 -> 5.5 mm gap between bobbins
cols, rows  = 4, 3
margin      = 13.0   # keeps the 20.5 mm bobbins inside the plate edge
fillet_r    = 6.0
tip_chamfer = 1.2

plate_w = (cols - 1) * pitch + 2 * margin
plate_d = (rows - 1) * pitch + 2 * margin

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(plate_w, plate_d, base_t, centered=(True, True, False))
    .edges("|Z")
    .fillet(fillet_r)
)

# ---------------- peg grid ----------------
xs = [(-(cols - 1) / 2.0 + i) * pitch for i in range(cols)]
ys = [(-(rows - 1) / 2.0 + j) * pitch for j in range(rows)]
pts = [(x, y) for y in ys for x in xs]

pegs = (
    cq.Workplane("XY")
    .workplane(offset=base_t)
    .pushPoints(pts)
    .circle(peg_d / 2.0)
    .extrude(peg_h)
)

result = base.union(pegs)

# soften the peg tips so a bobbin drops on easily
result = result.faces(">Z").edges().chamfer(tip_chamfer)

result = result.clean()

assert result.solids().size() == 1, "not a single solid"