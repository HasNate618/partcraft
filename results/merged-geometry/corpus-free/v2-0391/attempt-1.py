import cadquery as cq
import math

# --- parameters (mm) ---
top_od   = 90.0   # outer diameter at the top
base_od  = 65.0   # outer diameter at the base
height   = 85.0   # overall height
wall     = 3.0    # side wall thickness
base_t   = 4.0    # base thickness
rim_h    = 10.0   # height of the reinforced rim band at the top
rim_wall = 6.0    # wall thickness in the rim band
drain_d  = 5.0    # drain hole diameter
drain_r  = 20.0   # drain hole pitch radius
n_holes  = 3

def r_out(z):
    """outer radius of the taper at height z"""
    return base_od / 2.0 + (top_od - base_od) / 2.0 * (z / height)

z_rim = height - rim_h

# --- outer body: revolved taper, flat base, flat top ---
outer = (cq.Workplane("XZ")
         .moveTo(0, 0)
         .lineTo(base_od / 2.0, 0)
         .lineTo(top_od / 2.0, height)
         .lineTo(0, height)
         .close()
         .revolve(360, (0, 0, 0), (0, 1, 0)))

# --- inner cavity: 3 mm wall, 4 mm base, 6 mm wall in the top 10 mm (rim) ---
cavity = (cq.Workplane("XZ")
          .moveTo(0, base_t)
          .lineTo(r_out(base_t) - wall, base_t)
          .lineTo(r_out(z_rim) - wall, z_rim)
          .lineTo(r_out(z_rim) - rim_wall, z_rim)
          .lineTo(top_od / 2.0 - rim_wall, height + 2)
          .lineTo(0, height + 2)
          .close()
          .revolve(360, (0, 0, 0), (0, 1, 0)))

pot = outer.cut(cavity)

# --- three drain holes in the 4 mm base ---
holes = (cq.Workplane("XY")
         .pushPoints([(drain_r * math.cos(math.radians(a)),
                       drain_r * math.sin(math.radians(a)))
                      for a in [i * 360.0 / n_holes for i in range(n_holes)]])
         .circle(drain_d / 2.0)
         .extrude(base_t + 2))

pot = pot.cut(holes)

result = pot