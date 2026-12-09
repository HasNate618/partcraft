import cadquery as cq

# ---- dimensions (mm) ----
OD       = 140.0   # outer diameter of base / overall
BASE_T   = 4.0     # base plate thickness
RIM_ID   = 110.0   # inner (bore) diameter of the centering rim
RIM_T    = 3.0     # rim wall thickness -> rim OD = 116
RIM_H    = 18.0    # rim height above base
HOLE_D   = 6.0     # central drainage hole
FOOT_H   = 3.0     # feet projection below base
FOOT_W   = 10.0    # foot width (tangential)
FOOT_RI  = 44.0    # foot inner radius
FOOT_RO  = 66.0    # foot outer radius (kept inside OD/2 so it stays within the disc)
F        = 1.0     # global fillet radius

# ---- base disc (bottom face at z = FOOT_H) ----
base = (cq.Workplane("XY")
        .workplane(offset=FOOT_H)
        .circle(OD / 2.0)
        .extrude(BASE_T))

# ---- centering rim (annular wall) ----
rim = (cq.Workplane("XY")
       .workplane(offset=FOOT_H + BASE_T)
       .circle(RIM_ID / 2.0 + RIM_T)
       .extrude(RIM_H))

# bore that forms the pot seat / water reservoir
bore = (cq.Workplane("XY")
        .workplane(offset=FOOT_H + BASE_T)
        .circle(RIM_ID / 2.0)
        .extrude(RIM_H + 1.0))

part = base.union(rim).cut(bore)

# ---- four feet, 3 mm proud of the underside ----
foot_len = FOOT_RO - FOOT_RI
foot_r   = (FOOT_RO + FOOT_RI) / 2.0
feet = None
for i in range(4):
    pad = (cq.Workplane("XY")
           .box(foot_len, FOOT_W, FOOT_H)
           .translate((foot_r, 0, FOOT_H / 2.0))
           .rotate((0, 0, 0), (0, 0, 1), 90.0 * i))
    feet = pad if feet is None else feet.union(pad)

part = part.union(feet)

# ---- central drainage hole through the base ----
drain = (cq.Workplane("XY")
         .workplane(offset=-1.0)
         .circle(HOLE_D / 2.0)
         .extrude(FOOT_H + BASE_T + 2.0))

part = part.cut(drain)

# ---- fillet all edges ----
result = part.edges().fillet(F)