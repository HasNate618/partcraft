import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_T   = 8.0     # wall plate thickness (X)
PLATE_HW  = 35.0    # half width of plate (Y)
PLATE_H   = 80.0    # plate height (Z)
FOOT_L    = 24.0    # foot protrusion at the bottom (stable print base)
FOOT_H    = 8.0

WEB_HW    = 13.0    # half width of diagonal web (Y)
WEB_TOP   = 50.0    # Z of the top of the web / cup floor

CUP_CX    = 38.0    # cup axis distance from wall
CUP_RO    = 16.5    # cup outer radius
CUP_RI    = 12.75   # cup bore radius (25.5 bore -> 22..25 mm handles)
CUP_BOT   = 47.0
CUP_TOP   = 80.0
FLOOR_T   = 4.0

SCREW_Y   = 20.0
SCREW_Z   = 64.0
SCREW_R   = 2.6

# ---------------- wall plate with stabilising foot ----------------
plate_pts = [(0.0, 0.0), (FOOT_L, 0.0), (FOOT_L, FOOT_H),
             (PLATE_T, FOOT_H + (FOOT_L - PLATE_T)),
             (PLATE_T, PLATE_H), (0.0, PLATE_H)]
plate = (cq.Workplane("XZ")
         .polyline(plate_pts).close()
         .extrude(PLATE_HW, both=True))

# round the top of the plate
try:
    plate = plate.edges(cq.selectors.BoxSelector((-1, -40, PLATE_H - 1),
                                                 (PLATE_T + 1, 40, PLATE_H + 1))) \
                 .fillet(4.0)
except Exception:
    pass

# ---------------- diagonal web supporting the cup ----------------
web_pts = [(PLATE_T, 0.0), (CUP_CX, WEB_TOP), (PLATE_T, WEB_TOP)]
web = (cq.Workplane("XZ")
       .polyline(web_pts).close()
       .extrude(WEB_HW, both=True))

body = plate.union(web)

# ---------------- cup with vertical axis ----------------
boss = (cq.Workplane("XY")
        .transformed(offset=(CUP_CX, 0, CUP_BOT))
        .circle(CUP_RO)
        .extrude(CUP_TOP - CUP_BOT))
body = body.union(boss)

# handle bore
bore = (cq.Workplane("XY")
        .transformed(offset=(CUP_CX, 0, CUP_BOT + FLOOR_T))
        .circle(CUP_RI)
        .extrude(60.0))
body = body.cut(bore)

# lead-in chamfer on the bore
cone = cq.Solid.makeCone(CUP_RI + 1.6, CUP_RI, 1.6,
                         cq.Vector(CUP_CX, 0, CUP_TOP),
                         cq.Vector(0, 0, -1))
body = body.cut(cq.Workplane(obj=cone))

# ---------------- entry slot (slightly flared, opens to the front) ----------------
slot = (cq.Workplane("XY")
        .transformed(offset=(0, 0, CUP_BOT - 5.0))
        .polyline([(CUP_CX - 2.0, -10.5), (CUP_CX + 26.0, -13.5),
                   (CUP_CX + 26.0, 13.5), (CUP_CX - 2.0, 10.5)])
        .close()
        .extrude(60.0))
body = body.cut(slot)

# ---------------- drainage groove across the floor ----------------
drain = (cq.Workplane("XY")
         .transformed(offset=(CUP_CX - 10.0, -1.5, CUP_BOT + FLOOR_T - 2.2))
         .box(13.0, 3.0, 2.5, centered=False))
body = body.cut(drain)

# ---------------- screw holes + countersinks ----------------
for sy in (-SCREW_Y, SCREW_Y):
    h = (cq.Workplane("YZ")
         .transformed(offset=(sy, SCREW_Z, -4.0))
         .circle(SCREW_R)
         .extrude(PLATE_T + 8.0))
    body = body.cut(h)
    csk = cq.Solid.makeCone(5.2, SCREW_R, 2.6,
                            cq.Vector(PLATE_T, sy, SCREW_Z),
                            cq.Vector(-1, 0, 0))
    body = body.cut(cq.Workplane(obj=csk))

result = body.clean()