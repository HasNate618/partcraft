import cadquery as cq

# ---------------- parameters (mm) ----------------
DOWEL_D = 12.0                    # dowel the joint accepts
BORE_R  = DOWEL_D / 2 + 0.15      # 6.15 -> 12.3 mm bore, glue clearance
ARM     = 26.0                    # arm length from the corner origin
W       = 24.0                    # arm cross-section / part thickness
TIP     = 7.5                     # bore floor, measured from corner origin
FIL     = 3.0                     # radius of the long corner rounds
CS_L    = 2.5                     # countersink depth
CS_R    = BORE_R + CS_L           # 45 deg countersink

# ---------------- body: two perpendicular arms ----------------
body = cq.Workplane("XY").box(ARM, W, W).translate((ARM / 2, 0, 0))
body = body.union(cq.Workplane("XY").box(W, W, ARM).translate((0, 0, ARM / 2)))

# soften the eight long corner edges
body = body.edges("|Y").fillet(FIL)

# break the sharp rims on the two flat faces
body = body.faces(">Y").edges().chamfer(0.8)
body = body.faces("<Y").edges().chamfer(0.8)

# ---------------- dowel bores (blind: the two dowels cannot collide) ----------
drill_x = cq.Workplane("YZ", origin=(TIP, 0, 0)).circle(BORE_R).extrude(ARM + 1.0 - TIP)
drill_z = cq.Workplane("XY", origin=(0, 0, TIP)).circle(BORE_R).extrude(ARM + 1.0 - TIP)
body = body.cut(drill_x).cut(drill_z)

# ---------------- countersunk lead-ins at the two mouths ----------------
cs_x = cq.Solid.makeCone(CS_R, BORE_R, CS_L, cq.Vector(ARM + 0.5, 0, 0), cq.Vector(-1, 0, 0))
cs_z = cq.Solid.makeCone(CS_R, BORE_R, CS_L, cq.Vector(0, 0, ARM + 0.5), cq.Vector(0, 0, -1))
body = body.cut(cs_x).cut(cs_z)

result = body.clean().val()