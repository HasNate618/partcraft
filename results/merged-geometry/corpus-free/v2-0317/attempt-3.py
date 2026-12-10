import cadquery as cq

# ---------------- parameters (mm) ----------------
spout_od = 14.0          # spout outside diameter (fits typical grinder fill hole)
wall     = 1.6           # print wall thickness (4 perimeters @0.4)
spout_h  = 12.0          # straight spout length
top_od   = 60.0          # mouth diameter
total_h  = 50.0          # overall height

r_so = spout_od / 2.0            # 7.0
r_si = r_so - wall               # 5.4
r_to = top_od / 2.0              # 30.0
r_ti = r_to - wall               # 28.4
lip  = 0.8                       # rounding radius on the mouth rim
ch   = 0.6                       # lead-in chamfer at the spout tip

# profile in the XZ plane: local x = radius, local y = height above the tip
prof = (
    cq.Workplane("XZ")
    .moveTo(r_so - ch, 0.0)
    .lineTo(r_so, ch)                              # lead-in chamfer on the tip
    .lineTo(r_so, spout_h)                         # straight spout, outside
    .lineTo(r_to, total_h - lip)                   # conical body, outside
    .threePointArc((r_to - lip * 0.41421, total_h - lip * (1 - 0.41421)),
                   (r_to - lip, total_h))          # rounded outer lip
    .lineTo(r_ti, total_h)                         # flat rim land
    .lineTo(r_si, spout_h)                         # conical body, inside
    .lineTo(r_si, 0.0)                             # straight spout, inside
    .close()
)

result = prof.revolve(360, (0, 0, 0), (0, 1, 0))