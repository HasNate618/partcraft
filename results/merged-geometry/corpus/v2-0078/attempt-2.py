import cadquery as cq

# ---------- parameters (mm) ----------
BAR_D    = 15.0                  # bar the clip must fit
BORE_D   = 15.4                  # bore (0.4 clearance on a 15 mm bar)
WALL     = 3.0                   # wall thickness
OD       = BORE_D + 2 * WALL     # 21.4  (20 mm class C-clamp)
R_OUT    = OD / 2.0              # 10.7
R_IN     = BORE_D / 2.0          # 7.7

CLAMP_L  = 20.0                  # C-clamp width along the bar
LEVER_L  = 40.0                  # lever length
TOTAL_L  = 70.0                  # overall length
WIDTH    = 25.0                  # overall width
THK      = 3.0                   # lever / wall thickness

MOUTH_W  = 12.5                  # snap throat (bar must flex it open)
LEV_TOP  = -8.0                  # lever top face (0.3 below bore bottom)
LEV_BOT  = LEV_TOP - THK         # -11.0

# ---------- C-clamp ring (axis along +X) ----------
ring = cq.Workplane("YZ").circle(R_OUT).extrude(CLAMP_L)
bore = cq.Workplane("YZ", origin=(-1, 0, 0)).circle(R_IN).extrude(CLAMP_L + 2)
ring = ring.cut(bore)

# snap mouth: straight throat + 45 deg lead-in chamfers, cut along the bar axis
m = MOUTH_W / 2.0                # 6.25
f = m + 2.5                      # 8.75
mouth_pts = [(-m, -2.0), (-m, 8.0), (-f, 10.5), (-f, 14.0),
             (f, 14.0), (f, 10.5), (m, 8.0), (m, -2.0)]
mouth = cq.Workplane("YZ", origin=(-1, 0, 0)).polyline(mouth_pts).close().extrude(CLAMP_L + 2)
ring = ring.cut(mouth)

# ---------- neck + 40 mm lever (flat 3 mm blade under the bar) ----------
R_TIP = WIDTH / 2.0                       # 12.5 full round tip
X_TIP = TOTAL_L - R_TIP                   # 57.5
d = R_TIP * 0.7071

lever = (cq.Workplane("XY")
         .moveTo(15.0, -7.0)
         .lineTo(30.0, -WIDTH / 2.0)
         .lineTo(X_TIP, -WIDTH / 2.0)
         .threePointArc((X_TIP + d, -d), (TOTAL_L, 0.0))
         .threePointArc((X_TIP + d, d), (X_TIP, R_TIP))
         .lineTo(30.0, WIDTH / 2.0)
         .lineTo(15.0, 7.0)
         .close()
         .extrude(THK)
         .translate((0, 0, LEV_BOT)))

# ---------- single solid ----------
result = ring.union(lever)