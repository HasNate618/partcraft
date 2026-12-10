import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 282.0    # overall width (X)
WALL     = 8.0      # side wall thickness
BASE_T   = 8.0      # base plate thickness
DEPTH    = 160.0    # base plate depth (Y)
BODY_D   = 142.0    # rear face of side walls / back panel (Y)
LIP_T    = 14.0     # front lip thickness (Y)
LIP_H    = 30.0     # front lip top height (Z)
BP_Y     = 130.0    # back panel front face (Y)
BP_T     = 12.0     # back panel thickness
BP_H     = 68.0     # back panel top height (Z)  -> 30 deg tablet lean
PEN_R    = 4.5      # pen channel radius
PEN_L    = 236.0    # pen channel length

# ---- base plate ----
stand = cq.Workplane("XY").box(W, DEPTH, BASE_T, centered=(True, False, False))

# ---- front lip: stops the tablet's lower edge, doubles as a pen tray ----
lip = cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=(True, False, False))
stand = stand.union(lip)

# ---- back panel: tablet leans on its top edge ----
back = (cq.Workplane("XY")
        .box(W, BP_T, BP_H, centered=(True, False, False))
        .translate((0, BP_Y, 0)))
stand = stand.union(back)

# ---- side walls (cradle sides, brace the back panel) ----
prof = (cq.Workplane("YZ")
        .polyline([(0, 0), (BODY_D, 0), (BODY_D, BP_H), (0, LIP_H)])
        .close()
        .extrude(WALL))
wall_r = prof.translate((W / 2 - WALL, 0, 0))
wall_l = prof.translate((-W / 2, 0, 0))
stand = stand.union(wall_r).union(wall_l)

# ---- half-round pen channel along the top of the front lip ----
groove = (cq.Workplane("YZ").circle(PEN_R).extrude(PEN_L)
          .translate((-PEN_L / 2, LIP_T / 2, LIP_H - 0.5)))
stand = stand.cut(groove)

# ---- recessed pockets for rubber feet in the underside ----
feet = []
for fx in (-W / 2 + 26, W / 2 - 26):
    for fy in (30.0, 140.0):
        feet.append(cq.Solid.makeCone(6.0, 7.0, 1.5,
                                      cq.Vector(fx, fy, 1.5),
                                      cq.Vector(0, 0, -1)))
stand = stand.cut(cq.Workplane("XY").newObject(feet))

# ---- soften the back-rest contact edge ----
contact = stand.edges("|X").filter(
    lambda e: abs(e.center().y - BP_Y) < 0.6 and abs(e.center().z - BP_H) < 0.6)
stand = stand.fillet(1.5, contact.vals())

result = stand