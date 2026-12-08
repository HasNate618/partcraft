import cadquery as cq

# Sock drawer divider grid — resized to fit a 250 x 210 mm print bed.
# 3 x 3 cells at 65 mm pitch (fits typical rolled socks ~60-65 mm dia),
# 2.4 mm walls, 60 mm tall, chamfered top edges.

cell = 65.0
wall = 2.4
height = 60.0
cols, rows = 3, 3

W = cols * cell + (cols + 1) * wall   # 204.6 mm
D = rows * cell + (rows + 1) * wall   # 204.6 mm

result = cq.Workplane("XY").box(W, D, height, centered=(True, True, False))

x0 = -W / 2 + wall + cell / 2
y0 = -D / 2 + wall + cell / 2
pts = [(x0 + i * (cell + wall), y0 + j * (cell + wall))
       for i in range(cols) for j in range(rows)]

result = result.faces(">Z").workplane().pushPoints(pts).rect(cell, cell).cutThruAll()
result = result.edges(">Z").chamfer(0.8)