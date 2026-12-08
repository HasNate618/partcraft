import cadquery as cq

# Sock drawer divider: grid of cells so rolled socks stand upright.
# Cell 70 x 70 mm fits typical rolled socks (~60-70 mm diameter).
# Wall thickness 2.4 mm, wall height 60 mm, 5 x 4 cells -> ~364 x 292 mm footprint.

cell = 70.0
wall = 2.4
height = 60.0
cols, rows = 5, 4

W = cols * cell + (cols + 1) * wall
D = rows * cell + (rows + 1) * wall

result = cq.Workplane("XY").box(W, D, height, centered=(True, True, False))

# Cut the cell pockets through the full height
x0 = -W / 2 + wall + cell / 2
y0 = -D / 2 + wall + cell / 2
pts = [(x0 + i * (cell + wall), y0 + j * (cell + wall))
       for i in range(cols) for j in range(rows)]

result = result.faces(">Z").workplane().pushPoints(pts).rect(cell, cell).cutThruAll()

# Soften top edges so socks don't snag
result = result.edges(">Z").chamfer(0.8)