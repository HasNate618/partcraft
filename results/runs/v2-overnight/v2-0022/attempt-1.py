import cadquery as cq

# --- Succulent planter with saucer, all dimensions in mm ---
# Pot: 85 mm tall, 64 mm base dia, 84 mm top dia, 3 mm walls, 5 mm floor,
#      8 mm drainage hole, small rim lip at the top.
# Saucer: 110 mm dia, 12 mm tall, 3 mm floor, 9 mm deep recess that the
#         pot sits in (pot base contacts saucer floor -> one connected solid).

pot_h   = 85.0
bot_r   = 32.0
top_r   = 42.0
wall    = 3.0
floor_t = 5.0
drain_r = 4.0
rim_h   = 6.0
rim_r   = top_r + 2.5

# Pot body: lofted taper
pot = cq.Workplane("XY").circle(bot_r).workplane(offset=pot_h).circle(top_r).loft()
# Rim lip at the top
pot = pot.union(cq.Workplane("XY").workplane(offset=pot_h - rim_h).circle(rim_r).extrude(rim_h))

# Inner cavity (follows the taper, 3 mm wall, opens above the rim)
slope = (top_r - bot_r) / pot_h
r1 = bot_r + slope * floor_t - wall
r2 = top_r + slope * 1.0 - wall
cav = (cq.Workplane("XY").workplane(offset=floor_t)
       .circle(r1)
       .workplane(offset=pot_h - floor_t + 1.0)
       .circle(r2)
       .loft())
pot = pot.cut(cav)

# Drainage hole through the floor
pot = pot.cut(cq.Workplane("XY").workplane(offset=-1.0).circle(drain_r).extrude(floor_t + 2.0))

# --- Saucer ---
sau_r    = 55.0
sau_h    = 12.0
sau_floor = 3.0
recess_r = 46.0
pot = pot.translate((0, 0, sau_floor))  # pot base rests on saucer floor

sau = cq.Workplane("XY").circle(sau_r).extrude(sau_h)
sau = sau.cut(cq.Workplane("XY").workplane(offset=sau_floor).circle(recess_r).extrude(sau_h))
# Small chamfer on the saucer's outer top edge for looks/printability
sau = sau.edges(cq.selectors.NearestToPointSelector((sau_r, 0, sau_h))).chamfer(1.0)

result = sau.union(pot)