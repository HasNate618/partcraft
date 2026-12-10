import cadquery as cq

# ---------------- Parameters (mm) ----------------
L, W            = 130.0, 50.0      # footprint
H_BACK, H_FRONT = 35.0, 5.0        # wedge heights
SLOPE           = (H_BACK - H_FRONT) / L

SHELL_TOP = 7.0                    # material above the coin cavity
CAV_X0, CAV_X1 = 12.0, 100.0       # cavity limits in X
CAV_Y0, CAV_Y1 = 12.0, 38.0        # cavity limits in Y (26 mm wide)

RECESS_DEPTH, INSET = 3.0, 5.0     # rubber-foot recess
G_W, G_D, G_P = 2.5, 1.5, 8.0      # texture grooves: width, depth, pitch

z_top = lambda x: H_BACK - SLOPE * x

# ---------------- Wedge body ----------------
body = (cq.Workplane("XZ")
        .polyline([(0, 0), (L, 0), (L, H_FRONT), (0, H_BACK)])
        .close()
        .extrude(W))
bb = body.val().BoundingBox()
body = body.translate((0.0, -bb.ymin, 0.0))        # occupy y = 0..50

def box_sel(a, b):
    try:
        return cq.selectors.BoxSelector(a, b)
    except TypeError:
        return cq.selectors.BoxSelector((a, b))

# ---------------- Edge softening (single selector per call) ----------------
body = body.edges(">Z").fillet(3.0)                              # top back edge
body = body.edges("|Z").fillet(3.0)                              # vertical corners
body = body.edges(box_sel((60, -5, 15), (70, 55, 25))).fillet(2.5)  # slope edges

# ---------------- Coin cavity, open at the bottom ----------------
cav = (cq.Workplane("XZ")
       .polyline([(CAV_X0, -1.0), (CAV_X1, -1.0),
                  (CAV_X1, z_top(CAV_X1) - SHELL_TOP),
                  (CAV_X0, z_top(CAV_X0) - SHELL_TOP)])
       .close()
       .extrude(CAV_Y1 - CAV_Y0))
bb = cav.val().BoundingBox()
cav = cav.translate((0.0, CAV_Y0 - bb.ymin, 0.0))   # y = 12..38
body = body.cut(cav)                                # 25.2 mm deep at its back wall

# ---------------- Rubber-foot recess, 3 mm deep ----------------
body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .moveTo(L / 2.0, W / 2.0)
                .rect(L - 2 * INSET, W - 2 * INSET)
                .extrude(RECESS_DEPTH + 1.0))

# ---------------- Coin slot through the sloped top ----------------
body = body.cut(cq.Workplane("XY").box(25.0, 3.0, 24.0)
                .translate((47.5, 25.0, 20.0)))     # x 35..60, z 8..32

# ---------------- Waffle texture in the recess floor ----------------
zt = RECESS_DEPTH - G_D
gx = [INSET + G_P * k for k in range(16)]           # 5 .. 125
gy = [INSET + G_P * k for k in range(5)]            # 5 .. 37
g1 = (cq.Workplane("XY").workplane(offset=zt)
      .pushPoints([(x, W / 2.0) for x in gx])
      .rect(G_W, W - 2 * INSET).extrude(G_D + 2.0))
g2 = (cq.Workplane("XY").workplane(offset=zt)
      .pushPoints([(L / 2.0, y) for y in gy])
      .rect(L - 2 * INSET, G_W).extrude(G_D + 2.0))
body = body.cut(g1.union(g2))

result = body