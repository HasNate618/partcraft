import cadquery as cq

# ---------------- parameters (mm) ----------------
W        = 26.0     # width along the table edge (X)
GAP      = 20.0     # jaw opening for the tabletop (snug fit for ~20 mm tops)
LOW_T    = 4.5      # lower jaw thickness
UPP_T    = 4.5      # upper jaw thickness
Y_OUT    = -26.0    # outer face (cable holder body)
Y_COL    = -16.0    # column inner face
Y_SPINE  = -7.0     # clamp spine inner face
Y_LOWIN  = 22.0     # lower jaw inner end
Y_UPPIN  = 10.0     # upper jaw inner end

ZL = LOW_T                 # 4.5  top of lower jaw  = table underside
ZU = LOW_T + GAP           # 25.5 bottom of upper jaw = table top
ZT = ZU + UPP_T            # 30.0 top of part

def box(y0, y1, z0, z1, x0=0.0, x1=W):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

def prism_yz(pts, x0=0.0, x1=W):
    """closed polygon in the (Y,Z) plane, extruded along +X"""
    return (cq.Workplane("YZ").polyline(pts).close()
            .extrude(x1 - x0).translate((x0, 0, 0)))

# ---------------- main body ----------------
body = (box(Y_OUT, Y_LOWIN, 0.0, ZL)          # lower jaw
        .union(box(Y_OUT, Y_COL, 0.0, ZT))    # outer column (cable holder)
        .union(box(Y_COL, Y_SPINE, ZL, ZU))   # clamp spine
        .union(box(Y_OUT, Y_UPPIN, ZU, ZT)))  # upper jaw

# taper the top of the upper jaw (thin, compliant contact lip)
body = body.cut(prism_yz([(-3.0, ZT), (14.0, ZT - 4.25), (14.0, ZT + 3.0), (-3.0, ZT + 3.0)]))

# lead-in chamfer under the tip of the upper jaw
body = body.cut(prism_yz([(3.6, ZU - 0.05), (8.0, ZU - 0.05), (8.0, ZU + 2.2)]))

# lead-in chamfer on the inner end of the lower jaw
body = body.cut(prism_yz([(19.0, ZL + 0.05), (Y_LOWIN + 1.0, ZL + 0.05),
                          (Y_LOWIN + 1.0, ZL - 2.4)]))

# ---------------- stress-relief fillets at the jaw roots ----------------
def edges_at(shape, y, z, tol=0.2):
    return [e for e in shape.val().Edges()
            if abs(e.Center().y - y) < tol and abs(e.Center().z - z) < tol
            and abs(e.Center().x - W / 2.0) < W / 2.0 + 1.0]

for (yy, zz, rr) in [(Y_SPINE, ZL, 2.5), (Y_SPINE, ZU, 2.0)]:
    es = edges_at(body, yy, zz)
    if es:
        try:
            body = body.fillet(rr, es)
        except Exception as ex:
            print("fillet skipped", yy, zz, ex)

# ---------------- vertical cable keyhole (through the column) ----------------
CABLE_D = 5.6
SLOT_W  = 4.4
CY      = -21.8
CX      = W / 2.0

hole = (cq.Workplane("XY").center(CX, CY)
        .circle(CABLE_D / 2.0).extrude(ZT + 6.0).translate((0, 0, -3.0)))
slot = prism_yz([(Y_OUT - 3.0, -3.0), (CY, -3.0), (CY, ZT + 3.0), (Y_OUT - 3.0, ZT + 3.0)],
                CX - SLOT_W / 2.0, CX + SLOT_W / 2.0)
body = body.cut(hole).cut(slot)

# soften the two outer vertical corners
try:
    ve = [e for e in body.val().Edges()
          if abs(e.Center().y - Y_OUT) < 0.3
          and (abs(e.Center().x) < 0.3 or abs(e.Center().x - W) < 0.3)
          and abs(abs(e.tangentAt(0.5).z) - 1.0) < 0.1]
    if ve:
        body = body.fillet(2.0, ve)
except Exception as ex:
    print("outer fillet skipped", ex)

result = body
bb = result.val().BoundingBox()
print("bbox X", round(bb.xlen, 2), "Y", round(bb.ylen, 2), "Z", round(bb.zlen, 2))
print("volume", round(result.val().Volume(), 1))