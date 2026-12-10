import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 360.0, 240.0, 80.0     # overall envelope (X, Y, Z)
T_TOP   = 10.0                   # top plate thickness
T_SIDE  = 5.0                    # side / back wall thickness
LIP_H   = 25.0                   # rear riser lip height (above the top surface)
LIP_T   = 5.0                    # rear riser lip thickness
R       = 3.0                    # outer vertical corner radius

TOP_Z   = H - LIP_H              # top surface height = 55 mm
PLATE_B = TOP_Z - T_TOP          # underside of the top plate = 45 mm

# ---------------- outer shell ----------------
body = cq.Workplane("XY").box(W, D, TOP_Z, centered=(True, True, False))

# rear riser lip: rises 25 mm above the top surface, flush with the back edge
lip = (cq.Workplane("XY")
       .box(W, LIP_T, LIP_H, centered=(True, True, False))
       .translate((0, -(D - LIP_T) / 2, TOP_Z)))
body = body.union(lip).clean()

# ---------------- round the four outer vertical corners ----------------
long_verts = [e for e in body.edges("|Z").vals() if e.Length() > 50.0]
body = body.fillet(R, long_verts)

# ---------------- hollow out: open front + open bottom (keyboard bay) ----------------
bay_w = W - 2 * T_SIDE           # 350
bay_d = D - T_SIDE               # 235
bay = (cq.Workplane("XY")
       .box(bay_w, bay_d, PLATE_B + 10.0, centered=(True, True, False))
       .translate((0, D / 2 - bay_d / 2, -10.0)))
body = body.cut(bay).clean()

# ---------------- cable notch in the middle of the riser lip ----------------
notch = (cq.Workplane("XY")
         .box(40.0, LIP_T + 10.0, 15.0, centered=(True, True, False))
         .translate((0, -(D - LIP_T) / 2, H - 15.0)))
body = body.cut(notch)

# ---------------- soften the front edge of the top surface ----------------
front = body.edges(cq.selectors.BoxSelector((-W / 2 - 1, D / 2 - 0.6, TOP_Z - 0.6),
                                            ( W / 2 + 1, D / 2 + 1.0, TOP_Z + 0.6),
                                            True))
if front.size() > 0:
    body = body.fillet(2.5, front.vals())

result = body