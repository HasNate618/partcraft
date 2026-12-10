import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 246.0    # overall width (X) - fits a 250 mm bed
WALL     = 8.0      # side rail / wall thickness
BASE_T   = 8.0      # base plate thickness
DEPTH    = 160.0    # base plate depth (Y)
BODY_D   = 142.0    # rear face of rails / back panel (Y)
LIP_T    = 14.0     # front lip thickness (Y)
LIP_H    = 30.0     # front lip top height (Z)
LEAN     = 30.0     # tablet lean from horizontal (deg)
CH_Y0    = 26.0     # Y where the tablet's lower edge sits on the base
RAIL_Y0  = 40.0     # front face of the side rails
BP_Y     = 130.0    # back panel front face
BP_T     = 12.0     # back panel thickness
TAN      = math.tan(math.radians(LEAN))
BP_H     = BASE_T + TAN * (BP_Y - CH_Y0)      # back panel top = tablet plane
RAIL_H   = BASE_T + TAN * (RAIL_Y0 - CH_Y0)   # rail top at its front face
PEN_R    = 4.5      # pen channel radius
PEN_L    = 200.0    # pen channel length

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

# ---- side rails: their top edges lie exactly on the tablet's back plane ----
prof = (cq.Workplane("YZ")
        .polyline([(RAIL_Y0, BASE_T), (RAIL_Y0, RAIL_H), (BP_Y, BP_H),
                   (BODY_D, BP_H), (BODY_D, BASE_T)])
        .close()
        .extrude(WALL))
rail_r = prof.translate((W / 2 - WALL, 0, 0))
rail_l = prof.translate((-W / 2, 0, 0))
stand = stand.union(rail_r).union(rail_l)

# ---- half-round pen channel along the top of the front lip ----
groove = (cq.Workplane("YZ").circle(PEN_R).extrude(PEN_L)
          .translate((-PEN_L / 2, LIP_T / 2, LIP_H - 0.5)))
stand = stand.cut(groove)

# ---- recessed pockets for rubber feet in the underside ----
feet = []
for fx in (-95.0, 95.0):
    for fy in (30.0, 140.0):
        feet.append(cq.Solid.makeCone(6.0, 7.0, 1.5,
                                      cq.Vector(fx, fy, 1.5),
                                      cq.Vector(0, 0, -1)))
stand = stand.cut(cq.Workplane("XY").newObject(feet))

# ---- soften the back-rest contact edge ----
contact = stand.edges("|X").filter(
    lambda e: abs(e.Center().y - BP_Y) < 0.6 and abs(e.Center().z - BP_H) < 0.6)
if contact.vals():
    stand = contact.fillet(1.5)

result = stand