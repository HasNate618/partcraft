import cadquery as cq

# ---------------- parameters (mm) ----------------
ARM_W  = 90.0          # couch arm width the caddy straddles
B_WALL = 6.0           # saddle side-wall thickness
TOP_T  = 5.0           # saddle top plate thickness
LEN    = 150.0         # saddle top depth (along the arm)
DROP   = 120.0         # drop down each side
OUT_W  = ARM_W + 2*B_WALL   # 102 overall width across the arm

P_W    = 140.0         # pocket width (along the arm)
P_D    = 60.0          # pocket depth (out from the side wall)
P_H    = 50.0          # pocket height
P_WALL = 4.0           # pocket wall
P_BASE = 5.0           # pocket base
FACE   = OUT_W/2.0     # outer face of the side wall (+X)

# ---------------- over-arm saddle body ----------------
body = cq.Workplane("XY").box(OUT_W, LEN, DROP, centered=(True, True, False))
chan = (cq.Workplane("XY")
        .box(ARM_W, LEN + 40.0, DROP + 20.0, centered=(True, True, False))
        .translate((0, 0, TOP_T)))
body = body.cut(chan)

# rounded outer vertical corners
body = body.edges("|Z").filter(lambda e: abs(e.Center().x) > FACE - 1.0).fillet(4.0)
# rounded bottom rim (becomes the visible top of the saddle in use)
body = body.faces("<Z").edges().fillet(2.0)
# rounded wall top rims
body = body.faces(">Z").edges().fillet(1.5)

# ---------------- front pocket (fused to outer face) ----------------
pk = (cq.Workplane("XY")
      .box(P_D + 3.0, P_W, P_H, centered=(False, True, False))
      .translate((FACE - 3.0, 0, 0)))
# rounded outer vertical corners of the pocket
pk = pk.edges("|Z").filter(lambda e: e.Center().x > FACE + P_D - 1.0).fillet(5.0)
# pocket cavity: back wall of pocket is the saddle side wall itself
cav = (cq.Workplane("XY")
       .box(P_D - P_WALL, P_W - 2*P_WALL, P_H + 10.0, centered=(False, True, False))
       .translate((FACE, 0, P_BASE)))
pk = pk.cut(cav)
# soften the exposed pocket rim
pk = (pk.faces(">Z").edges()
      .filter(lambda e: abs(e.Center().y) > P_W/2 - 1.0 or e.Center().x > FACE + P_D - 2.0)
      .fillet(1.2))

result = body.union(pk)