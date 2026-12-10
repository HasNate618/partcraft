import cadquery as cq

# ---------------------------------------------------------------
# Recycling-bag stand: bottomless rectangular tube so a bag can be
# dropped in, its mouth folded over the rim and its handles hooked
# into rim slots. Wide foot flange for stability. Prints upright,
# no supports: all walls vertical, hole "roofs" are 45 deg gables.
# ---------------------------------------------------------------

W, D   = 180.0, 130.0     # tube outer size
H      = 200.0            # overall height
T      = 6.0              # wall thickness
FL_W   = 204.0            # foot flange outer size
FL_D   = 154.0
FL_T   = 14.0             # foot flange height
IN_W   = W - 2*T          # 168
IN_D   = D - 2*T          # 118

# ---- outer body: foot flange + tube ----
flange = cq.Workplane("XY").rect(FL_W, FL_D).extrude(FL_T)
tube   = (cq.Workplane("XY").workplane(offset=FL_T)
          .rect(W, D).extrude(H - FL_T))
body = flange.union(tube)

# ---- hollow it out through the bottom (bag hangs to the floor) ----
cavity = (cq.Workplane("XY").workplane(offset=-1.0)
          .rect(IN_W, IN_D).extrude(H + 2.0))
body = body.cut(cavity)

# ---- self-supporting openings: rectangle with a 45 deg gable roof ----
def gable_pts(w, z0, z1):
    return [(-w/2, z0), (w/2, z0), (w/2, z1), (0.0, z1 + w/2), (-w/2, z1)]

# long sides: sketch on YZ (local u=Y, v=Z), extrude along +X
long_hole = (cq.Workplane("YZ").polyline(gable_pts(90.0, 40.0, 110.0))
             .close().extrude(80.0))
body = body.cut(long_hole.translate((70.0, 0, 0)))     # +X wall
body = body.cut(long_hole.translate((-150.0, 0, 0)))   # -X wall

# short sides: same prism rotated 90 deg about Z, then placed
short_hole = (cq.Workplane("YZ").polyline(gable_pts(60.0, 40.0, 110.0))
              .close().extrude(80.0))
body = body.cut(short_hole.rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 40.0, 0)))
body = body.cut(short_hole.rotate((0, 0, 0), (0, 0, 1), -90).translate((0, -40.0, 0)))

# ---- rim slots for bag handles (cut down from the top edge) ----
for sx in (1, -1):
    body = body.cut(cq.Workplane("XY").box(10, 10, 44).translate((sx*87.0, 0, 202.0)))
for sy in (1, -1):
    body = body.cut(cq.Workplane("XY").box(10, 10, 44).translate((0, sy*62.0, 202.0)))

# ---- soften the rim so the bag film is not cut ----
try:
    body = body.faces(">Z").edges().fillet(2.0)
except Exception:
    pass

result = body