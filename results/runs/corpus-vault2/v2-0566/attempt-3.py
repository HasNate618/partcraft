import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 400.0   # overall width  (X)
D        = 250.0   # overall depth  (Y)
H        = 110.0   # overall height at the rear (Z)
TOP_T    = 15.0    # top plate thickness
SIDE_T   = 6.0     # side panel thickness
FRONT_H  = 70.0    # clear front opening height (keyboard stowage)
BACK_T   = 6.0     # rear wall thickness
CABLE_W  = 80.0    # rear cable gap width
CABLE_H  = 55.0    # rear cable gap height (open to the floor)

Z_UNDER_F = FRONT_H                 # 70 : underside of top at the front
Z_UNDER_R = H - TOP_T               # 95 : underside of top at the rear
SLOPE     = (Z_UNDER_R - Z_UNDER_F) / D   # 0.1 rise per mm of depth

# ---------------- outer wedge ----------------
outer_pts = [(0.0, 0.0), (D, 0.0), (D, H), (0.0, FRONT_H + TOP_T)]
outer = (cq.Workplane("YZ").polyline(outer_pts).close()
         .extrude(W / 2.0, both=True))

# ---------------- keyboard cavity (open front + open bottom) ----------------
yb = D - BACK_T                                   # 244 : inner face of rear wall
cav_pts = [(-1.0, 0.0),
           (yb, 0.0),
           (yb, Z_UNDER_F + SLOPE * yb),
           (-1.0, Z_UNDER_F - SLOPE)]
cav = (cq.Workplane("YZ").polyline(cav_pts).close()
       .extrude((W - 2.0 * SIDE_T) / 2.0, both=True))

result = outer.cut(cav)

# ---------------- rear cable gap ----------------
gap = (cq.Workplane("XY", origin=(0.0, D - BACK_T / 2.0, -0.5))
       .box(CABLE_W, BACK_T + 2.0, CABLE_H + 1.0, centered=(True, True, False)))
result = result.cut(gap)

# ---------------- edge treatment ----------------
# cable-gap upper corners (edges running along Y at z = CABLE_H)
gap_edges = result.edges("|Y").filter(lambda e: abs(e.Center().z - CABLE_H) < 0.5)
result = result.edges(gap_edges).fillet(8.0)

# outer vertical corners + top edges, one uniform radius
outer_verts = result.edges("|Z").filter(lambda e: abs(abs(e.Center().x) - W / 2.0) < 0.1)
top_edges = result.edges("|X").filter(lambda e: e.Center().z > FRONT_H + TOP_T - 1.0)
result = result.edges(outer_verts).edges(top_edges).fillet(5.0)

result = result.clean()