import cadquery as cq

# ---------------- Parameters (mm) ----------------
L       = 130.0          # length (X)
W       = 50.0           # width  (Y)
H_BACK  = 35.0           # height at back (x=0)
H_FRONT = 5.0            # height at front (x=L)
SLOPE   = (H_BACK - H_FRONT) / L          # 0.2308  (~13 deg)

SHELL_TOP = 7.0          # material above the coin cavity (vertical)
CAV_X0, CAV_X1 = 12.0, 100.0              # cavity extent in X
CAV_Y0, CAV_Y1 = 12.0, 38.0               # cavity extent in Y (26 wide)

RECESS_DEPTH = 3.0       # rubber-foot recess depth
RECESS_INSET = 5.0       # inset from the perimeter

def z_top(x):  return H_BACK - SLOPE * x          # top surface
def z_ceil(x): return z_top(x) - SHELL_TOP        # cavity ceiling (parallel to top)

# ---------------- Wedge body ----------------
body = (cq.Workplane("XZ")
        .polyline([(0, 0), (L, 0), (L, H_FRONT), (0, H_BACK)])
        .close()
        .extrude(W))
bb = body.val().BoundingBox()
body = body.translate((0.0, -bb.ymin, 0.0))       # put it in y = 0..50

# ---------------- Coin cavity (open at the bottom) ----------------
cav_pts = [(CAV_X0, -1.0), (CAV_X1, -1.0),
           (CAV_X1, z_ceil(CAV_X1)), (CAV_X0, z_ceil(CAV_X0))]
cav = cq.Workplane("XZ").polyline(cav_pts).close().extrude(CAV_Y1 - CAV_Y0)
bb = cav.val().BoundingBox()
cav = cav.translate((0.0, CAV_Y0 - bb.ymin, 0.0))
body = body.cut(cav)                              # ~25 mm deep at the back wall

# ---------------- Rubber-foot recess, 3 mm deep ----------------
rec = (cq.Workplane("XY")
       .moveTo(L / 2.0, W / 2.0)
       .rect(L - 2 * RECESS_INSET, W - 2 * RECESS_INSET)
       .extrude(RECESS_DEPTH + 1.0)
       .translate((0.0, 0.0, -1.0)))
body = body.cut(rec)

# ---------------- Softening fillets (on the simple solid, fast) ----------------
body = body.edges("|X").edges(">Z").fillet(3.0)    # two long edges of the slope
body = body.edges("|Z").fillet(4.0)                # four vertical corners
body = body.edges("|Y").edges(">Z").fillet(4.0)    # top back edge

# ---------------- Coin slot through the sloped top ----------------
slot = (cq.Workplane("XY").box(25.0, 3.0, 24.0)
        .translate((47.5, 25.0, 20.0)))           # x 35..60, z 8..32
body = body.cut(slot)

# ---------------- Texture in the recess floor (waffle grooves) ----------------
G_W, G_D, G_P = 2.5, 1.5, 8.0                     # width, depth, pitch
grooves_x = [RECESS_INSET + G_P * k for k in range(16)]      # 5 .. 125
grooves_y = [RECESS_INSET + G_P * k for k in range(5)]       # 5 .. 37
zt = RECESS_DEPTH - G_D
g1 = (cq.Workplane("XY").workplane(offset=zt)
      .pushPoints([(x, W / 2.0) for x in grooves_x])
      .rect(G_W, W - 2 * RECESS_INSET)
      .extrude(G_D + 2.0))
g2 = (cq.Workplane("XY").workplane(offset=zt)
      .pushPoints([(L / 2.0, y) for y in grooves_y])
      .rect(L - 2 * RECESS_INSET, G_W)
      .extrude(G_D + 2.0))
body = body.cut(g1.union(g2))

result = body