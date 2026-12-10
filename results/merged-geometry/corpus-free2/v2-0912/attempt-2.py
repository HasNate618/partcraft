import cadquery as cq

# ---------------- parameters (mm) ----------------
BORE_D   = 8.5    # clearance bore for a nominal 8 mm shaft
BODY_D   = 16.0   # collar body OD
BODY_L   = 10.0   # collar body length = the amount it spaces the gear out
FLANGE_D = 22.0   # locating flange OD, butts flat against the gear face
FLANGE_T = 2.5    # flange thickness
CHAM     = 0.6    # lead-in / edge break
PILOT_D  = 3.4    # M4 tap drill for the set screw
TOTAL_L  = BODY_L + FLANGE_T

# ---------------- blank: flange disc + collar body ----------------
flange = cq.Workplane("XY").circle(FLANGE_D / 2).extrude(FLANGE_T)
body = (cq.Workplane("XY")
        .workplane(offset=FLANGE_T)
        .circle(BODY_D / 2)
        .extrude(BODY_L))
part = flange.union(body)

# ---------------- through bore ----------------
part = part.cut(cq.Workplane("XY")
                .workplane(offset=-1.0)
                .circle(BORE_D / 2)
                .extrude(TOTAL_L + 2.0))

# ---------------- blend flange face into body (stress relief) ----------------
part = part.edges(cq.selectors.BoxSelector(
    (-BODY_D / 2 - 1, -BODY_D / 2 - 1, FLANGE_T - 0.1),
    (BODY_D / 2 + 1, BODY_D / 2 + 1, FLANGE_T + 0.1),
)).fillet(1.0)

# ---------------- edge breaks / lead-ins ----------------
part = part.faces(">Z").edges().chamfer(CHAM)   # top face, outer + bore
part = part.faces("<Z").edges().chamfer(CHAM)   # bed face, outer + bore

# ---------------- radial set-screw hole (M4), through one wall ----------------
z_screw = FLANGE_T + BODY_L * 0.7               # sits 3 mm down from the top
screw = (cq.Workplane("YZ", origin=(0, 0, z_screw))
         .circle(PILOT_D / 2)
         .extrude(BODY_D / 2 + 3.0))            # from axis out through +X wall
part = part.cut(screw)

result = part