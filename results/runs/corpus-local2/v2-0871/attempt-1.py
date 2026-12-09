import cadquery as cq

# ---------------- parameters (mm) ----------------
tube_d = 24.0          # tube diameter to be cradled
clear = 0.25           # running clearance so the tube drops in without binding
R = tube_d / 2 + clear  # cradle radius

base_x, base_y, base_z = 70.0, 42.0, 6.0   # mounting plate
blk_x, blk_y, blk_z = 36.0, 34.0, 24.0     # upright U-block
lip = 6.0                                  # groove wall height above groove axis
cz = base_z + blk_z - lip                  # groove axis height = 24.0
hole_d = 4.5                               # M4 clearance
hx, hy = 27.0, 14.0                        # hole pattern

# ---------------- mounting plate ----------------
base = cq.Workplane("XY").box(base_x, base_y, base_z, centered=(True, True, False))
base = base.edges("|Z").fillet(6.0)        # rounded corners

# ---------------- upright block (U side walls) ----------------
block = (
    cq.Workplane("XY")
    .workplane(offset=base_z)
    .box(blk_x, blk_y, blk_z, centered=(True, True, False))
)
block = block.edges(">Z").chamfer(1.0)     # de-burred top rim

part = base.union(block)

# ---------------- cradle groove (axis along Y) ----------------
groove = cq.Workplane(obj=cq.Solid.makeCylinder(
    R, blk_y + 20.0,
    cq.Vector(0, -(blk_y + 20.0) / 2, cz),
    cq.Vector(0, 1, 0)))
part = part.cut(groove)

# ---------------- mounting holes ----------------
holes = (
    cq.Workplane("XY")
    .pushPoints([(hx, hy), (-hx, hy), (hx, -hy), (-hx, -hy)])
    .circle(hole_d / 2)
    .extrude(base_z + 2.0)
    .translate((0, 0, -1.0))
)
part = part.cut(holes)

result = part