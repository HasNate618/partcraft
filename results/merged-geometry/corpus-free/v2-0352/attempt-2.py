import cadquery as cq

# ---------------- parameters (mm) ----------------
top_od   = 100.0     # outer diameter of the funnel mouth
spout_od = 15.0      # outer diameter of the spout
cone_h   = 90.0      # height of the conical section
spout_l  = 60.0      # length of the cylindrical spout
wall     = 2.0       # wall thickness

r_top    = top_od / 2.0        # 50.0
r_spout  = spout_od / 2.0      # 7.5
r_bore   = r_spout - wall      # 5.5  -> 11 mm bore
r_top_in = r_top - wall        # 48.0 -> 96 mm inner mouth
z_joint  = spout_l             # 60
z_top    = spout_l + cone_h    # 150
slope    = (r_top - r_spout) / cone_h

# ---------------- outer body ----------------
spout = cq.Workplane("XY").circle(r_spout).extrude(spout_l)

cone = (
    cq.Workplane("XY")
    .workplane(offset=z_joint)
    .circle(r_spout)
    .workplane(offset=cone_h)
    .circle(r_top)
    .loft()
)
outer = spout.union(cone)

# ---------------- hollow interior ----------------
bore = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .circle(r_bore)
    .extrude(spout_l + 1.0)
)

ext = 5.0  # extend cavity past the mouth for a clean boolean
cone_in = (
    cq.Workplane("XY")
    .workplane(offset=z_joint)
    .circle(r_bore)
    .workplane(offset=cone_h + ext)
    .circle(r_bore + slope * (cone_h + ext))
    .loft()
)

cavity = bore.union(cone_in)

result = outer.cut(cavity)

# soften the outside spout / cone junction (strength + cleaner print)
result = result.edges(cq.selectors.NearestToPointSelector((r_spout, 0.0, z_joint))).fillet(2.0)

# ease the spout outlet on the inside so material flows cleanly
result = result.edges(cq.selectors.NearestToPointSelector((r_bore, 0.0, 0.0))).chamfer(0.6)