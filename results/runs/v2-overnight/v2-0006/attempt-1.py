import cadquery as cq

# Soap dish with true drainage: slatted floor, raised underside air gap,
# side exit channels so water never sits under the bar.
# Outer footprint 120 x 85 mm, wall 3 mm, floor 3 mm, 4 mm air gap underneath.

L, W = 120.0, 85.0          # outer length / width
wall = 3.0                  # side wall thickness
corner_r = 12.0             # outer corner radius
floor_t = 3.0               # floor (slat deck) thickness
gap_h = 4.0                 # air gap under the dish (foot ring height)
rim_h = 18.0                # wall height above floor top
total_h = gap_h + floor_t + rim_h   # 25 mm

# --- outer body: rounded box, hollowed to leave floor + walls ---
outer = (cq.Workplane("XY")
         .box(L, W, total_h, centered=(True, True, False))
         .edges("|Z").fillet(corner_r))

inner = (cq.Workplane("XY").workplane(offset=gap_h + floor_t)
         .box(L - 2*wall, W - 2*wall, rim_h + 1, centered=(True, True, False))
         .edges("|Z").fillet(corner_r - wall))
dish = outer.cut(inner)

# --- underside pocket: leaves a 10 mm perimeter foot ring, 4 mm air gap ---
pocket = (cq.Workplane("XY")
          .box(L - 20, W - 20, gap_h, centered=(True, True, False))
          .edges("|Z").fillet(8.0))
dish = dish.cut(pocket)

# --- drainage slots through the floor: 7 obround slots, 8 wide x 65 long,
#     5 mm ribs between them; bar rests on the ribs, water falls through ---
slot_xs = [-39, -26, -13, 0, 13, 26, 39]
slots = (cq.Workplane("XY")
         .pushPoints([(x, 0) for x in slot_xs])
         .slot2D(65.0, 8.0, 90)
         .extrude(gap_h + floor_t + 1))
dish = dish.cut(slots)

# --- exit channels: notches through the foot ring on both long sides so
#     water draining under the dish runs off instead of pooling ---
notches = (cq.Workplane("XY")
           .pushPoints([(x, W/2 - 5) for x in (-30, 30)])
           .box(10, 14, gap_h, centered=(True, True, False))
           .union(
               cq.Workplane("XY")
               .pushPoints([(x, -(W/2 - 5)) for x in (-30, 30)])
               .box(10, 14, gap_h, centered=(True, True, False))))
dish = dish.cut(notches)

# --- soften the top rim ---
dish = dish.edges(">Z").chamfer(0.8)

result = dish