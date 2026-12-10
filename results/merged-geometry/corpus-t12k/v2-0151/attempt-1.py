import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_T   = 8.0     # wall plate thickness (X)
PLATE_HW  = 35.0    # half width of plate (Y)
PLATE_H   = 90.0    # plate height (Z)
FOOT_L    = 24.0    # foot protrusion at the bottom (for stable printing)
FOOT_H    = 8.0

WEB_HW    = 13.0    # half width of diagonal web (Y)
WEB_TOP   = 50.0    # Z of the top of the web / cup floor

CUP_CX    = 38.0    # cup axis, distance from wall
CUP_RO    = 16.5    # cup outer radius
CUP_RI    = 12.75   # cup bore radius (25.5 bore -> 22..25 mm handles)
CUP_BOT   = 47.0
CUP_TOP   = 80.0

# ---------------- wall plate with stabilising foot ----------------
# profile in XZ, extruded +/- Y
plate_pts = [(0.0, 0.0), (FOOT_L, 0.0), (FOOT_L, FOOT_H),
             (PLATE_T, FOOT_H + (FOOT_L - PLATE_T)),
             (PLATE_T, PLATE_H), (0.0, PLATE_H)]
plate = (cq.Workplane("XZ")
         .polyline(plate_pts).close()
         .extrude(PLATE_HW, both=True))

# ---------------- diagonal web supporting the cup ----------------
web_pts = [(PLATE_T, 0.0), (CUP_CX, WEB_TOP), (PLATE_T, WEB_TOP)]
web = (cq.Workplane("XZ")
       .polyline(web_pts).close()
       .extrude(WEB_HW, both=True))

body = plate.union(web)

# ---------------- cup (vertical axis) ----------------
boss = (cq.Workplane("XY")
        .transformed(offset=(CUP_CX, 0, CUP_BOT))
        .circle(CUP_RO)
        .extrude(CUP_TOP - CUP_BOT))

body = body.union(boss)

# bore for the handle
bore = (cq.Workplane("XY")
        .transformed(offset=(CUP_CX, 0, CUP_BOT + 3.0))
        .circle(CUP_RI)
        .extrude(60.0))
body = body.cut(bore)

# ---------------- entry slot (flared, opening to the front) ----------------
slot = (cq.Workplane("XY")
        .transformed(offset=(0, 0, CUP_BOT - 4.0))
        .polyline([(CUP_CX - 2.0, -10.5), (CUP_CX + 24.0, -13.0),
                   (CUP_CX + 24.0, 13.0), (CUP_CX - 2.0, 10.5)])
        .close()
        .extrude(60.0))
body = body.cut(slot)

# ---------------- drainage groove in the floor ----------------
drain = (cq.Workplane("XY")
         .transformed(offset=(CUP_CX - 12.0, -1.5, CUP_BOT + 3.0))
         .box(14.0, 3.0, 2.5, centered=False))
body = body.cut(drain)

# ---------------- screw holes + countersinks ----------------
for z in (26.0, 74.0):
    h = (cq.Workplane("YZ")
         .transformed(offset=(0, z, -4.0))
         .circle(2.6)
         .extrude(PLATE_T + 8.0))
    body = body.cut(h)
    cs = (cq.Workplane("YZ")
          .transformed(offset=(0, z, -0.1), rotate=(0, 180, 0))
          .circle(5.2)
          .workplane(offset=-2.6)
          .circle(0.0)
          .loft())
    body = body.cut(cs)

# ---------------- soften edges ----------------
result = body.clean()