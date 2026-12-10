import cadquery as cq

# ---- parameters (mm) ----
W = 90.0          # overall width  (X)
D = 110.0         # overall depth  (Y)
H = 140.0         # overall height (Z)
T = 5.0           # plate thickness (upright and base)
GUS_L = 40.0      # gusset leg length (up the upright / forward along the base)
GUS_T = 12.0      # gusset thickness (X)

HOLE_D = 4.0      # clearance hole for M4
CSK_D = 8.3       # countersink head diameter (M4 flat head)
CSK_DEPTH = (CSK_D - HOLE_D) / 2.0   # 90 deg countersink -> 2.15 mm deep
HOLE_Y = 92.0
HOLE_XS = (-30.0, 0.0, 30.0)

REC_X, REC_Y = 84.0, 76.0            # felt recess footprint
REC_DEPTH = 1.0
REC_CY = 8.0 + REC_Y / 2.0           # recess spans Y 8..84

# ---- L-shaped body: profile in YZ, extruded across the width ----
body = (cq.Workplane("YZ")
        .polyline([(0, 0), (D, 0), (D, T), (T, T), (T, H), (0, H)])
        .close()
        .extrude(W / 2.0, both=True))

# ---- triangular gussets at the two ends of the upright (book side) ----
for x0 in (-W / 2.0, W / 2.0 - GUS_T):
    gus = (cq.Workplane("YZ", origin=(x0, 0, 0))
           .polyline([(T, T), (T + GUS_L, T), (T, T + GUS_L)])
           .close()
           .extrude(GUS_T))
    body = body.union(gus)

# ---- countersunk screw holes in the base ----
for x in HOLE_XS:
    body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                    .center(x, HOLE_Y).circle(HOLE_D / 2.0).extrude(T + 2.0))
    csk = cq.Solid.makeCone(HOLE_D / 2.0, HOLE_D / 2.0 + CSK_DEPTH + 0.2,
                            CSK_DEPTH + 0.2,
                            pnt=cq.Vector(x, HOLE_Y, T - CSK_DEPTH),
                            dir=cq.Vector(0, 0, 1))
    body = body.cut(cq.Workplane(obj=csk))

# ---- felt recess in the base underside ----
body = body.cut(cq.Workplane("XY").workplane(offset=-1.0)
                .center(0, REC_CY).rect(REC_X, REC_Y).extrude(REC_DEPTH + 1.0))

result = body