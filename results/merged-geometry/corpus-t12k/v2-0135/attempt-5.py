import cadquery as cq

# ---------------- parameters (mm) ----------------
OUT_X, OUT_Y = 222.0, 208.0      # overall footprint (fits 250 x 210 bed)
R_CORNER     = 18.0              # rounded plan corners
BASE_T       = 5.0               # floor thickness
WALL         = 6.0               # side / back / front wall thickness
BACK_H       = 30.0              # heel-stop wall height
SIDE_H       = 20.0              # side wall height
FRONT_H      = 10.0              # front retaining lip height
DIV_W        = 10.0              # centre divider thickness
DIV_H        = 26.0              # centre divider height
DIV_NOSE_Y   = 158.0             # divider starts to ramp down here
DIV_END_Y    = 176.0             # divider tip (front opening)
SLOT_Y0      = 8.0               # inner face of heel wall
SLOT_Y1      = OUT_Y - WALL      # inner face of front lip
X0, X1       = -OUT_X/2, OUT_X/2


def slab(x0, x1, y0, y1, z0, z1):
    """Axis aligned box from (x0,y0,z0) to (x1,y1,z1)."""
    return (cq.Workplane("XY")
            .center((x0 + x1) / 2.0, (y0 + y1) / 2.0)
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))
            .translate((0, 0, z0)))


# ---------------- outer block ----------------
body = (cq.Workplane("XY")
        .box(OUT_X, OUT_Y, BACK_H, centered=(True, False, False))
        .edges("|Z").fillet(R_CORNER))

# ---------------- two shoe slots ----------------
body = body.cut(slab(X0 + WALL, -DIV_W / 2, SLOT_Y0, SLOT_Y1, BASE_T, BACK_H + 10))
body = body.cut(slab(DIV_W / 2, X1 - WALL, SLOT_Y0, SLOT_Y1, BASE_T, BACK_H + 10))

# ---------------- centre divider: flat top, then ramped nose ----------------
body = body.cut(slab(-DIV_W / 2, DIV_W / 2, SLOT_Y0, DIV_NOSE_Y, DIV_H, BACK_H + 10))

nose = (cq.Workplane("YZ")
        .polyline([(DIV_NOSE_Y, DIV_H), (DIV_END_Y, BASE_T + 3.0),
                   (DIV_END_Y, BACK_H + 10), (DIV_NOSE_Y, BACK_H + 10)])
        .close()
        .extrude(DIV_W / 2, both=True))
body = body.cut(nose)

# remove divider in front of the nose so the toe end is one open bay
body = body.cut(slab(-DIV_W / 2, DIV_W / 2, DIV_END_Y, OUT_Y + 1, BASE_T, BACK_H + 10))

# ---------------- side walls ramp down to the front lip ----------------
ramp = (cq.Workplane("YZ")
        .polyline([(170.0, SIDE_H), (190.0, FRONT_H),
                   (190.0, BACK_H + 10), (170.0, BACK_H + 10)])
        .close()
        .extrude(OUT_X, both=True))
body = body.cut(ramp)
body = body.cut(slab(X0 - 5, X1 + 5, 190.0, OUT_Y + 1, FRONT_H, BACK_H + 10))

# ---------------- ventilation / drain holes in the floor ----------------
pts = []
for sy in (30.0, 70.0, 110.0, 150.0, 188.0):
    for sx in (-84.5, -54.5, -24.5, 24.5, 54.5, 84.5):
        pts.append((sx, sy))
holes = cq.Workplane("XY").pushPoints(pts).circle(4.5).extrude(BASE_T + 2, both=True)
body = body.cut(holes)

result = body