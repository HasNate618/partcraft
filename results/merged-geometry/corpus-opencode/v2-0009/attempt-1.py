import cadquery as cq
import math

# ---- dimensions (mm) ----
R_out   = 55.0    # coaster radius  -> 110 dia overall
H       = 9.0     # overall thickness
R_well  = 50.0    # mug recess radius -> 100 dia well (fits a 95 mm mug base)
Z_floor = 4.5     # recess depth from top -> well floor
r_out_top = 2.0   # rounded outer top edge
r_in_top  = 1.5   # rounded rim inner (top) edge
r_floor   = 2.0   # fillet where well wall meets floor
cham      = 0.6   # bottom edge chamfer (helps first layer)

# ---- profile points in (r, z) ----
# outer top round, centre (53, 7)
p1  = (R_out, H - r_out_top)                        # (55, 7)
p2  = (R_out - r_out_top, H)                        # (53, 9)
m12 = (53 + r_out_top*math.cos(math.radians(45)),
       7  + r_out_top*math.sin(math.radians(45)))   # (54.414, 8.414)

# rim inner round, centre (51.5, 7.5)
q1 = (R_well + r_in_top, H)                         # (51.5, 9)
q2 = (R_well, H - r_in_top)                         # (50, 7.5)
mq = (51.5 + r_in_top*math.cos(math.radians(135)),
      7.5  + r_in_top*math.sin(math.radians(135)))  # (50.439, 8.561)

# well floor fillet, centre (48, 6.5)
f1 = (R_well, Z_floor + r_floor)                    # (50, 6.5)
f2 = (R_well - r_floor, Z_floor)                    # (48, 4.5)
mf = (48 + r_floor*math.cos(math.radians(-45)),
      6.5 + r_floor*math.sin(math.radians(-45)))    # (49.414, 5.086)

profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_out - cham, 0)
    .lineTo(R_out, cham)
    .lineTo(*p1)
    .threePointArc(m12, p2)
    .lineTo(*q1)
    .threePointArc(mq, q2)
    .lineTo(*f1)
    .threePointArc(mf, f2)
    .lineTo(0, Z_floor)
    .close()
)

result = profile.revolve(360, (0, 0), (0, 1))
result = result.clean()