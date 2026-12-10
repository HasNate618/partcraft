import cadquery as cq

# ---- parameters (mm) ----
L, W, H, T = 300.0, 60.0, 50.0, 2.0      # length, width, height, wall
FW, FT, FL = 15.0, 5.0, 28.0             # flange: outward width, thickness, length along X
HX, HY = 125.0, 37.5                     # hole centres (250 mm apart along the length)
HD = 4.0                                 # hole diameter
NW, ND = 10.0, 20.0                      # cable notch width / depth

# ---- U-channel cross-section, open top, back at Z=0 ----
pts = [(-W/2, 0), (W/2, 0), (W/2, H), (W/2 - T, H),
       (W/2 - T, T), (-W/2 + T, T), (-W/2 + T, H), (-W/2, H)]
body = (cq.Workplane("YZ").polyline(pts).close()
        .extrude(L).translate((-L/2, 0, 0)))

# ---- two mounting flanges (tabs on opposite rims, diagonal) ----
flange_a = (cq.Workplane("XY").box(FL, FW + T, FT, centered=False)
            .translate((-HX - FL/2, W/2 - T, H - FT)))
flange_b = (cq.Workplane("XY").box(FL, FW + T, FT, centered=False)
            .translate((HX - FL/2, -W/2 - FW, H - FT)))
body = body.union(flange_a).union(flange_b)

# ---- 4 mm mounting holes ----
for x, y in ((-HX, HY), (HX, -HY)):
    hole = (cq.Workplane("XY").center(x, y).circle(HD/2)
            .extrude(FT + 8).translate((0, 0, H - FT - 4)))
    body = body.cut(hole)

# ---- 10 mm cable entry notch at each end (top of both side walls) ----
for s in (-1, 1):
    x0 = s * (L/2 - NW) if s > 0 else -(L/2 + 1)
    notch = (cq.Workplane("XY").box(NW + 1, W + 4, ND + 1, centered=False)
             .translate((x0, -(W + 4)/2, H - ND)))
    body = body.cut(notch)

result = body