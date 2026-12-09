import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 26.0     # width along the table edge (X)
GAP      = 21.0     # jaw opening for the tabletop
LOW_T    = 4.5      # lower jaw thickness
UPP_T    = 4.5      # upper jaw thickness
Y_OUT    = -26.0    # outer face (column)
Y_COL    = -16.0    # column inner face
Y_SPINE  = -9.0     # clamp spine inner face
Y_LOWIN  = 22.0     # lower jaw inner end
Y_UPPIN  = 6.0      # upper jaw inner end

Z0    = 0.0
ZL    = LOW_T                 # 4.5  top of lower jaw = table underside
ZU    = LOW_T + GAP           # 25.5 bottom of upper jaw = table top
ZT    = ZU + UPP_T            # 30.0 top of part

def box(y0, y1, z0, z1, x0=0.0, x1=W):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# ---------------- main body ----------------
body = (box(Y_OUT, Y_LOWIN, Z0, ZL)          # lower jaw
        .union(box(Y_OUT, Y_COL, Z0, ZT))    # outer column (cable holder body)
        .union(box(Y_COL, Y_SPINE, ZL, ZU))  # clamp spine
        .union(box(Y_OUT, Y_UPPIN, ZU, ZT))) # upper jaw

# taper top of upper jaw toward the tip (thinner lip -> less overhang sag)
taper = (cq.Workplane("XY")
         .polyline([(-3.0, ZT), (12.0, ZT - 3.75), (12.0, ZT + 2.0), (-3.0, ZT + 2.0)])
         .close()
         .extrude(W + 4.0)
         .translate((W / 2.0 + 2.0 + 0.0, 0, 0)))
taper = taper.translate((-W / 2.0 - 2.0, 0, 0))  # centre the extrusion in X
body = body.cut(taper)

# lead-in chamfer on the underside of the upper jaw tip
cham_u = (cq.Workplane("XY")
          .polyline([(4.0, ZU - 0.01), (7.0, ZU - 0.01), (7.0, ZU + 1.6)])
          .close()
          .extrude(W + 4.0)
          .translate((-W / 2.0 - 2.0, 0, 0)))
body = body.cut(cham_u)

# lead-in chamfer on the inner end of the lower jaw
cham_l = (cq.Workplane("XY")
          .polyline([(19.0, ZL + 0.01), (Y_LOWIN + 1.0, ZL + 0.01), (Y_LOWIN + 1.0, ZL - 2.2)])
          .close()
          .extrude(W + 4.0)
          .translate((-W / 2.0 - 2.0, 0, 0)))
body = body.cut(cham_l)

# ---------------- stress-relief fillets at the jaw roots ----------------
def edges_at(shape, y, z, tol=0.15):
    return [e for e in shape.Edges()
            if abs(e.Center().y - y) < tol and abs(e.Center().z - z) < tol]

for (yy, zz, rr) in [(Y_SPINE, ZL, 2.5), (Y_SPINE, ZU, 2.0)]:
    es = edges_at(body, yy, zz)
    if es:
        try:
            body = body.fillet(rr, es)
        except Exception as ex:
            print("fillet skipped", yy, zz, ex)

# ---------------- cable keyhole (vertical, through) ----------------
CABLE_D = 5.6
SLOT_W  = 4.4
CY      = -21.8
CX      = W / 2.0

hole = (cq.Workplane("XY").center(CX, CY)
        .circle(CABLE_D / 2.0).extrude(ZT + 4.0).translate((0, 0, -2.0)))
slot = (cq.Workplane("XY")
        .polyline([(CX - SLOT_W / 2, Y_OUT - 2.0), (CX + SLOT_W / 2, Y_OUT - 2.0),
                   (CX + SLOT_W / 2, CY), (CX - SLOT_W / 2, CY)])
        .close().extrude(ZT + 4.0).translate((0, 0, -2.0)))
body = body.cut(hole).cut(slot)

# soften the outer vertical edges
try:
    outer = [e for e in body.Edges()
             if abs(e.Center().y - Y_OUT) < 0.2 and abs(e.Center().x - W / 2.0) > W / 2.0 - 1.0]
    outer = [e for e in outer if e.Center().y < Y_OUT + 0.2]
    # vertical edges at x=0 / x=W on the outer face
    ve = [e for e in body.Edges() if e.Center().y < Y_OUT + 0.2
          and (abs(e.Center().x) < 0.2 or abs(e.Center().x - W) < 0.2)
          and abs(e.Center().y - Y_OUT) < 1.0]
    if ve:
        body = body.fillet(3.0, ve)
except Exception as ex:
    print("outer fillet skipped", ex)

result = body

bb = result.val().BoundingBox()
print("bbox", bb.xlen, bb.ylen, bb.zlen)
print("volume", result.val().Volume())