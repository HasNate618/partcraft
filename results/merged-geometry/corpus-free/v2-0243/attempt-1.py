import cadquery as cq

# --- parameters (mm) ---
cell   = 30.0   # cell footprint, fits standard ~25 mm dia spools
cols   = 4
rows   = 3
div    = 1.8    # divider thickness
wall   = 2.4
base   = 2.4
H      = 52.0   # overall height
rim    = 5.0    # rim height above dividers
pin_d  = 4.5    # spool centring pin
pin_h  = 12.0   # pin height above floor

ix = cols*cell + (cols-1)*div
iy = rows*cell + (rows-1)*div
X  = ix + 2*wall
Y  = iy + 2*wall
zb = base - 1.0          # divider / pin roots sunk into the floor for a clean fuse
dt = H - rim             # divider top
dh = dt - zb

# --- outer shell ---
outer = (cq.Workplane("XY").rect(X, Y).extrude(H)
         .edges("|Z").fillet(6.0))
cavity = (cq.Workplane("XY").workplane(offset=base)
          .rect(ix, iy).extrude(H + 1.0)
          .edges("|Z").fillet(3.6))

box = outer.cut(cavity)
box = box.edges("<Z").fillet(1.0)     # soft bottom edge
box = box.edges(">Z").fillet(0.8)     # soft rim edge

# --- divider grid ---
dx_div = [-ix/2 + i*(cell+div) - div/2 for i in range(1, cols)]
dy_div = [-iy/2 + j*(cell+div) - div/2 for j in range(1, rows)]

grid_x = (cq.Workplane("XY").workplane(offset=zb)
          .pushPoints([(x, 0) for x in dx_div])
          .rect(div, iy + 1.0).extrude(dh))
grid_y = (cq.Workplane("XY").workplane(offset=zb)
          .pushPoints([(0, y) for y in dy_div])
          .rect(ix + 1.0, div).extrude(dh))

# --- centring pins at cell centres ---
cx = [-ix/2 + cell/2 + i*(cell+div) for i in range(cols)]
cy = [-iy/2 + cell/2 + j*(cell+div) for j in range(rows)]
pins = (cq.Workplane("XY").workplane(offset=zb)
        .pushPoints([(x, y) for x in cx for y in cy])
        .circle(pin_d/2).extrude(pin_h + 1.0))

result = box.union(grid_x.val()).union(grid_y.val()).union(pins.val())