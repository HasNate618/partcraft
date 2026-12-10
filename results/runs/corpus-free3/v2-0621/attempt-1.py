import cadquery as cq

W, D, H = 200.0, 120.0, 30.0      # outer footprint / height
BASE, WALL, CORNER = 3.0, 3.0, 10.0
DIV_T = 3.0                        # divider thickness
DIV_H = 28.0                       # divider top (2 mm below rim for easy reach)

# ---- outer shell ----
shell = (cq.Workplane("XY").rect(W, D).extrude(H)
         .edges("|Z").fillet(CORNER))

# ---- inner cavity (base 3 mm, walls 3 mm, open top) ----
cavity = (cq.Workplane("XY").workplane(offset=BASE)
          .rect(W - 2*WALL, D - 2*WALL)
          .extrude(H - BASE + 1.0)
          .edges("|Z").fillet(CORNER - WALL))

tray = shell.cut(cavity)

# round over the top rim (outer + inner top edges)
tray = tray.edges(">Z").fillet(1.2)

# ---- dividers ----
iy = D/2 - WALL + 1.5   # ends buried 1.5 mm into the side walls
ix_end = W/2 - WALL + 1.0

# two cross walls splitting the length into 60 / 60 / 68 mm bays
for xc in (-35.5, 27.5):
    d = (cq.Workplane("XY").workplane(offset=BASE)
         .center(xc, 0.0)
         .rect(DIV_T, 2*iy)
         .extrude(DIV_H - BASE))
    tray = tray.union(d)

# one wall splitting the wide right bay into two small-parts cubbies
d = (cq.Workplane("XY").workplane(offset=BASE)
     .center(62.5, 0.0)
     .rect(98.0 - 27.0, DIV_T)
     .extrude(DIV_H - BASE))
tray = tray.union(d)

result = tray