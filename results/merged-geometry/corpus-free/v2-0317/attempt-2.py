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
cone_h = total_h - spout_h       # 38.0
slope  = (r_to - r_so) / cone_h  # dr/dz of the cone

# ---------------- outer body ----------------
spout = cq.Solid.makeCylinder(r_so, spout_h + 0.8,
                              cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
cone  = cq.Solid.makeCone(r_so, r_to, cone_h,
                          cq.Vector(0, 0, spout_h), cq.Vector(0, 0, 1))
body  = spout.fuse(cone)

# ---------------- inner cavity ----------------
# bore of the spout, extending below the tip so the cut is clean
bore = cq.Solid.makeCylinder(r_si, spout_h + 1.3,
                             cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1))
# inner cone, extended 1mm above the rim for a clean cut
inner_cone = cq.Solid.makeCone(r_si, r_ti + slope * 1.0, cone_h + 1.0,
                               cq.Vector(0, 0, spout_h), cq.Vector(0, 0, 1))
cavity = bore.fuse(inner_cone)

solid = body.cut(cavity)

# ---------------- finishing touches ----------------
result = cq.Workplane("XY").add(solid)
# soft entry chamfer on the spout tip
result = result.edges(cq.selectors.NearestToPointSelector((r_so, 0, 0))).chamfer(0.9)
# rounded outer lip of the mouth
result = result.edges(cq.selectors.NearestToPointSelector((r_to, 0, total_h))).fillet(0.8)