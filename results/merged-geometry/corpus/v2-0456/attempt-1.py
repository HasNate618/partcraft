import cadquery as cq

# ---------------- parameters (mm) ----------------
W, D, H = 480.0, 200.0, 75.0     # overall width (X), depth (Y), height (Z)
TOP_T   = 6.0                    # top plate thickness
WALL    = 5.0                    # perimeter wall thickness
EDGE_R  = 4.0                    # top + vertical edge radius
RIB_W, RIB_H = 50.0, 60.0        # stiffening rib thickness (X) / height (Z)
CAV_H   = H - TOP_T              # 69 mm tall open underside
POST    = 25.0                   # corner foot post size
PAD_D, PAD_DEP = 10.0, 3.0       # rubber pad recess diameter / depth
CABLE_D, CABLE_X, CABLE_Z = 50.0, -65.0, 35.0   # rear cable hole

# ---------------- outer shell with rounded edges ----------------
part = cq.Workplane("XY").box(W, D, H, centered=(True, True, False))
part = part.edges("|Z").fillet(EDGE_R)              # 4 outer vertical corners
part = part.faces(">Z").edges().fillet(EDGE_R)      # top perimeter edges

# ---------------- hollow underside (open bottom, 6 mm top plate) ----------------
cavity = (cq.Workplane("XY")
          .box(W - 2*WALL, D - 2*WALL, CAV_H + 1.0, centered=(True, True, False))
          .translate((0, 0, -1.0)))
part = part.cut(cavity)

# ---------------- three stiffening ribs (front-to-back, hung from top plate) ----------------
for cx in (-130.0, 0.0, 130.0):
    part = part.union(cq.Workplane("XY")
                      .box(RIB_W, D - 2*WALL, RIB_H, centered=(True, True, False))
                      .translate((cx, 0, CAV_H - RIB_H)))

# ---------------- corner foot posts (give the pad recesses solid material) ----------------
for sx in (-1.0, 1.0):
    for sy in (-1.0, 1.0):
        part = part.union(cq.Workplane("XY")
                          .box(POST, POST, CAV_H, centered=(True, True, False))
                          .translate((sx*(W/2 - WALL - POST/2),
                                      sy*(D/2 - WALL - POST/2), 0.0)))

# ---------------- 50 mm rear cable hole (through rear wall, between ribs) ----------------
part = part.cut(cq.Workplane("XZ")
                .center(CABLE_X, CABLE_Z)
                .circle(CABLE_D/2)
                .extrude(150.0, both=True))

# ---------------- 10 mm rubber pad recesses, one per corner ----------------
for sx in (-1.0, 1.0):
    for sy in (-1.0, 1.0):
        part = part.cut(cq.Workplane("XY")
                        .center(sx*(W/2 - 12.0), sy*(D/2 - 12.0))
                        .circle(PAD_D/2)
                        .extrude(PAD_DEP))

result = part