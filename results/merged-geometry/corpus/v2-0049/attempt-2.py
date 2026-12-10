import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H, TIP = 150.0, 60.0, 45.0, 6.0      # wedge: length, width, back height, tip thickness
POCKET_D = 2.2                              # rubber-pad recess depth in the base
PX0, PX1 = 8.0, 138.0                       # recess extents along X
PY = 24.0                                   # recess half-width along Y
TAB_T, TAB_W = 14.0, 34.0                   # pull tab thickness / width
TAB_Z0, TAB_Z1 = 38.0, 66.0                 # tab bottom (buried in wedge) / top
TAB_X1 = L
TAB_X0 = TAB_X1 - TAB_T
HOLE_R, HOLE_Z = 5.5, 55.0                  # lanyard hole

def pick(shape, pred):
    return [e for e in shape.edges().vals() if pred(e)]

def near(v, p, tol=0.8):
    return abs(v.x - p[0]) < tol and abs(v.y - p[1]) < tol and abs(v.z - p[2]) < tol

# ---------------- wedge body ----------------
body = (cq.Workplane("XZ")
        .moveTo(0, 0).lineTo(L, 0).lineTo(L, H).lineTo(0, TIP).close()
        .extrude(W / 2.0, both=True))

body = body.fillet(10.0, edgeList=pick(body, lambda e: near(e.Center(), (L, 0, H))))   # back top
body = body.fillet(7.0,  edgeList=pick(body, lambda e: near(e.Center(), (L, 0, 0))))   # back bottom
body = body.fillet(2.5,  edgeList=pick(body, lambda e: near(e.Center(), (0, 0, TIP)))) # tip nose
body = body.fillet(4.0,  edgeList=pick(body, lambda e: abs(abs(e.Center().y) - W / 2.0) < 0.3
                                                     and e.Center().z > 5.0
                                                     and e.Center().x < L - 20))       # ramp side edges
body = body.chamfer(1.2, edgeList=pick(body, lambda e: abs(e.Center().x) < 0.3
                                                     and abs(abs(e.Center().y) - W / 2.0) < 0.3))

# ---------------- rubber-pad recess in the base, with ribs ----------------
pocket = (cq.Workplane("XY")
          .box(PX1 - PX0, 2 * PY, POCKET_D + 1.0, centered=(False, True, False))
          .translate((PX0, 0, -1.0)))
body = body.cut(pocket)
for yy in (-15.0, 0.0, 15.0):
    rib = (cq.Workplane("XY")
           .box(PX1 - PX0, 5.0, POCKET_D + 0.2, centered=(False, True, False))
           .translate((PX0, yy, 0.0)))
    body = body.union(rib)

# ---------------- rear pull tab ----------------
tab = (cq.Workplane("XY")
       .box(TAB_T, TAB_W, TAB_Z1 - TAB_Z0, centered=(False, True, False))
       .translate((TAB_X0, 0, TAB_Z0)))
tab = tab.fillet(5.0, [e for e in tab.edges().vals() if abs(e.Center().z - TAB_Z1) < 0.3])
body = body.union(tab)

hole = (cq.Workplane("YZ").center(0, HOLE_Z).circle(HOLE_R).extrude(60.0)
        .translate((125.0, 0, 0)))
body = body.cut(hole)

result = body