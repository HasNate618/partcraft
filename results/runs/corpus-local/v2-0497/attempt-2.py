import cadquery as cq

# ---- Riser block for a monitor arm base -------------------------------------
L = 160.0   # footprint X
W = 130.0   # footprint Y
H = 70.0    # height (added clearance under the arm base)

block = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z").fillet(12.0)
)

# soften top and bottom perimeter (bottom chamfer also kills elephant foot)
block = block.faces(">Z").edges().chamfer(2.0)
block = block.faces("<Z").edges().chamfer(1.5)

# shallow locating recess so the arm's base plate can't walk off the top
pocket = (
    cq.Workplane("XY")
    .box(104.0, 104.0, 12.0, centered=(True, True, False))
    .translate((0.0, 0.0, H - 4.0))
    .edges("|Z").fillet(10.0)
)
block = block.cut(pocket)

# rear cable notch, full height, rounded vertical corners
notch = (
    cq.Workplane("XY")
    .box(32.0, 44.0, H, centered=(True, True, False))
    .translate((0.0, W / 2.0, 0.0))
    .edges("|Z").fillet(6.0)
)
block = block.cut(notch)

# pockets underneath for four self-adhesive rubber feet
feet = (
    cq.Workplane("XY")
    .pushPoints([(-52.0, 30.0), (52.0, 30.0), (-52.0, -30.0), (52.0, -30.0)])
    .circle(12.0)
    .extrude(1.5)
)
block = block.cut(feet)

result = block