import cadquery as cq

# ---------------- parameters ----------------
W       = 200.0   # outer footprint (fits a 220 mm bed)
H       = 46.0    # overall height
RIM     = 12.0    # rim width around the board seat
POCKET  = W - 2*RIM      # 176 mm board seat
PDEPTH  = 12.0    # board seat depth (board up to 12 mm thick)
PFLOOR  = H - PDEPTH     # 34 mm -> seat floor height

# ---------------- body ----------------
body = (cq.Workplane("XY")
        .box(W, W, H, centered=(True, True, False))
        .edges("|Z").fillet(14)
        .faces(">Z").chamfer(2.0)
        .faces("<Z").chamfer(4.0))

# ---------------- hollow underside (dome, self-supporting) ----------------
dome = (cq.Workplane("XZ")
        .moveTo(0, 0)
        .lineTo(74.0, 0)
        .threePointArc((52.0, 18.6), (0.0, 26.0))
        .close()
        .revolve(360, (0, 0, 0), (0, 0, 1)))
body = body.cut(dome)

# ---------------- board seat ----------------
pocket = (cq.Workplane("XY")
          .workplane(offset=PFLOOR)
          .rect(POCKET, POCKET)
          .extrude(PDEPTH + 6))
body = body.cut(pocket)

# ---------------- finger scallops (front / back) ----------------
for sy in (1, -1):
    notch = (cq.Workplane("XY")
             .workplane(offset=PFLOOR)
             .center(0, sy*86.0)
             .circle(12.0)
             .extrude(PDEPTH + 6))
    body = body.cut(notch)

# ---------------- soft lead-in on the seat rim ----------------
seat = (cq.Workplane("XY")
        .workplane(offset=PFLOOR + PDEPTH - 2.0)
        .rect(POCKET + 4.0, POCKET + 4.0)
        .rect(POCKET - 4.0, POCKET - 4.0)
        .extrude(6.0))
body = body.cut(seat)

result = body