import cadquery as cq

W, H = 55.0, 30.0          # width, height
T = 4.0                    # back plate (magnet carrier) thickness -> "4 mm thick body"
GAP = 3.0                  # paper gap
JAW_T = 2.0                # front jaw thickness
MOUTH = 20.0               # mouth depth (paper insertion depth)
BASE_H = H - MOUTH         # 10 mm solid base, mouth floor
TAB_OUT = 5.0              # finger tab protrusion at the front
TAB_H = 5.0                # finger tab height
R_CORNER = 6.0             # rounded silhouette corners
DEPTH = T + GAP + JAW_T    # 9 mm total body depth

# ---- main blocks ---------------------------------------------------
back = cq.Workplane("XY").box(W, T, H, centered=(True, False, False))
base = cq.Workplane("XY").box(W, DEPTH, BASE_H, centered=(True, False, False))
jaw = (cq.Workplane("XY")
       .box(W, JAW_T, MOUTH, centered=(True, False, False))
       .translate((0, T + GAP, BASE_H)))
tab = (cq.Workplane("XY")
       .box(W, TAB_OUT, TAB_H, centered=(True, False, False))
       .translate((0, DEPTH, H - TAB_H)))

body = back.union(base).union(jaw).union(tab)

# ---- rounded outer silhouette (radius on all vertical-rib corners) --
sil = (cq.Workplane("XY")
       .box(W, DEPTH + TAB_OUT + 10, H, centered=(True, False, False))
       .translate((0, -5, 0))
       .edges("|Y").fillet(R_CORNER))
body = body.intersect(sil)

# ---- magnet recess in the back: 12 x 8 x 3, centred ---------------
mag = (cq.Workplane("XY")
       .box(12, 3, 8, centered=(True, False, True))
       .translate((0, 0, H / 2)))
body = body.cut(mag)

# ---- soften the finger tab and the mouth floor ---------------------
body = body.edges(cq.selectors.BoxSelector((-30, 13, 29), (30, 15, 31))).fillet(2.0)
body = body.edges(cq.selectors.BoxSelector((-30, 8, 24), (30, 10, 26))).fillet(1.5)
body = body.edges(cq.selectors.BoxSelector((-30, 6, 9), (30, 8, 11))).fillet(2.0)
body = body.edges(cq.selectors.BoxSelector((-30, 3, 9), (30, 5, 11))).fillet(1.5)

result = body