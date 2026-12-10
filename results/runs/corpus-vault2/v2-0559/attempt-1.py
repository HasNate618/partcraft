import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W       = 60.0    # overall width  (X)
D       = 55.0    # base depth    (Y)
H       = 80.0    # overall height
T_BASE  = 5.0     # base plate thickness
T_WALL  = 3.0     # back panel / lip wall thickness
ANG     = 65.0    # back angle from horizontal
LIP_H   = 10.0    # lip height above base top
LIP_T   = 3.0     # lip thickness
GAP_W   = 7.0     # cable gap width
FOOT_Y  = 43.0    # back-panel front face where it meets base top
GAP_END = 50.0    # cable channel front end (just past phone port)

a  = math.radians(ANG)
ta = math.tan(a)
nx, nz = math.sin(a), math.cos(a)

front_top_y = FOOT_Y - (H - T_BASE) / ta          # front face of panel at Z = H
back_foot_y = FOOT_Y - T_WALL * nx                # back face of panel at Z = T_BASE
back_top_y  = front_top_y - T_WALL * nx           # back face of panel at Z = H

# ---------------- base plate ----------------
base = (cq.Workplane("XY")
        .box(W, D, T_BASE)
        .translate((0, D / 2, T_BASE / 2)))
base = base.edges("|Z").fillet(4.0)

# ---------------- leaning back panel (65 deg) ----------------
panel = (cq.Workplane("YZ")
         .moveTo(FOOT_Y, T_BASE)
         .lineTo(front_top_y, H)
         .lineTo(back_top_y, H)
         .lineTo(back_foot_y, T_BASE)
         .close()
         .extrude(W / 2, both=True))

# ---------------- front lip ----------------
lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H)
       .translate((0, D - LIP_T / 2, T_BASE + LIP_H / 2)))

body = base.union(panel).union(lip)

# small fillet where the panel foot blends into the base top
foot_edges = (body.edges("|X")
              .filterBy(lambda e: abs(e.Center().z - T_BASE) < 1e-6
                        and 38.0 < e.Center().y < 46.0))
body = foot_edges.fillet(1.5)

# ---------------- cable gap: 7 mm wide channel through base, open at rear ----------------
slot = (cq.Workplane("XY")
        .box(GAP_W, GAP_END, T_BASE + 2)
        .translate((0, GAP_END / 2, T_BASE / 2)))
body = body.cut(slot)

result = body