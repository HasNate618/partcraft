import cadquery as cq

# Workshop caddy: 200 x 120 x 60 mm
# - 24-pocket grid: 6.5 mm square holes on 12 mm centres (6 cols x 4 rows),
#   through a raised deck into the cavity below (bit holders drop in)
# - two 30 mm diameter tape wells, 20 mm deep, on pedestals in the open bay
# - pen rail: full-length channel 22 mm wide, 15 mm deep along the front long edge

L, W, H = 200.0, 120.0, 60.0
wall = 3.0
floor = 5.0

# --- outer body ---
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# --- main open compartment (behind the pen rail) ---
# cavity: x -97..97, y -32..57, open top, floor at z=5
cav = (cq.Workplane("XY", origin=(0, 12.5, 5))
       .box(194, 89, 56, centered=(True, True, False)))
body = body.cut(cav)

# --- raised bit deck inside the cavity, top at z=40 ---
deck = (cq.Workplane("XY", origin=(-51, 12.5, 5))
        .box(92, 89, 35, centered=(True, True, False)))
body = body.union(deck)

# --- tape well pedestals (38 mm outer, 20 mm tall) ---
tape_centers = [(25.0, 12.5), (68.0, 12.5)]
ped = (cq.Workplane("XY", origin=(0, 0, 5))
       .pushPoints(tape_centers).circle(19.0).extrude(25))
body = body.union(ped)

# --- pen rail channel along front long edge: 22 wide, 15 deep, open ends ---
rail = (cq.Workplane("XY", origin=(0, -46, 45))
        .box(202, 22, 16, centered=(True, True, False)))
body = body.cut(rail)

# --- tape wells: 30 mm dia, 20 mm deep from pedestal top (z=30 -> z=10) ---
pockets = (cq.Workplane("XY", origin=(0, 0, 10))
           .pushPoints(tape_centers).circle(15.0).extrude(21))
body = body.cut(pockets)

# --- 24 square pockets: 6.5 mm on 12 mm centres, through deck and floor ---
xs = [-81, -69, -57, -45, -33, -21]
ys = [-5.5, 6.5, 18.5, 30.5]
pts = [(x, y) for x in xs for y in ys]
holes = (cq.Workplane("XY", origin=(0, 0, -1))
         .pushPoints(pts).rect(6.5, 6.5).extrude(42))
body = body.cut(holes)

result = body