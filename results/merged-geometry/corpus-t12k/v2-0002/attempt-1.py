import cadquery as cq

# ------------------------------------------------------------------
# Slow cooker LID PROP
#   X: -22.5 (inside pot) .. +10.5 (outside pot), rim slot = x in [-5.5, 5.5]
#   Z: rim top plane = 0, up = +
# ------------------------------------------------------------------

# --- 1. rim clamp: a C-clamp that hooks over the pot rim (11 mm gap) ---
inner_block = cq.Workplane("XY").box(16.5, 34.0, 37.5).translate((-2.75, 0, -11.25))
outer_jaw   = cq.Workplane("XY").box(5.0, 34.0, 57.5).translate((8.0, 0, -21.25))
body = inner_block.union(outer_jaw)

# slot (open at the bottom) with a lead-in flare so it slides onto the rim
slot = (cq.Workplane("XZ")
        .polyline([(-5.5, 0), (5.5, 0), (5.5, -30), (7.5, -52), (-7.5, -52), (-5.5, -30)])
        .close()
        .extrude(20, both=True))
body = body.cut(slot)

# --- 2. upright arm hugging the inside of the pot wall ---
arm = cq.Workplane("XY").box(5.0, 24.0, 58.0).translate((-8.5, 0, 29.0))

# --- 3. cradle: floor at z=50 that the tilted lid edge drops into ---
#        45 deg underside so it prints without support
cradle = (cq.Workplane("XZ")
          .polyline([(-9.0, 34.0), (-22.5, 46.0), (-22.5, 58.0),
                     (-19.5, 58.0), (-19.5, 50.0), (-9.0, 50.0)])
          .close()
          .extrude(12, both=True))

result = body.union(arm).union(cradle)