import cadquery as cq

L, W, H, HN = 130.0, 50.0, 35.0, 5.0      # length, width, back height, nose height
SLOPE = (H - HN) / L                       # 0.2308 mm/mm

# ---------------- 1. wedge body ----------------
body = (cq.Workplane("XZ")
        .polyline([(0, 0), (0, H), (L, HN), (L, 0)]).close()
        .extrude(W)
        .translate((0, W, 0)))

def pick(wp, direction, pred):
    return wp.edges(direction).filter(pred)

# round the two vertical edges at the nose
body = pick(body, "|Z", lambda e: e.Center().x > L - 1).fillet(5.0)
# round the top back edge
body = pick(body, "|Y", lambda e: e.Center().z > H - 1).fillet(6.0)
# soften the two long sloped top edges
body = pick(body, None,
    lambda e: 0.1 < abs(e.tangentAt(0).z) < 0.9 and e.Length() > 100).fillet(2.5)

# ---------------- 2. coin cavity (25 mm deep at the back, tapering forward) ----------------
CX0, CX1 = 11.0, 105.0          # cavity limits in X
CY0, CY1 = 11.0, 39.0           # cavity limits in Y  (28 mm wide)
zc0 = 25.0                      # ceiling height over the base at the back  -> 25 mm deep
zc1 = zc0 - SLOPE * (CX1 - CX0)

cav = (cq.Workplane("XZ")
       .polyline([(CX0, -2), (CX0, zc0), (CX1, zc1), (CX1, -2)]).close()
       .extrude(W + 2)
       .translate((0, W + 1, 0)))
cav = cav.fillet(6.0, cav.edges("|Y").filterBy(lambda e: e.Center().z > 10))
cav = cav.fillet(2.5, cav.edges("|Y").filterBy(lambda e: 0.0 < e.Center().z < 10))
body = body.cut(cav)

# ---------------- 3. rubber-foot recess (3 mm deep ring around the base) ----------------
def block(x0, y0, z0, x1, y1, z1):
    return (cq.Workplane("XY", origin=((x0 + x1) / 2, (y0 + y1) / 2, z0))
            .rect(x1 - x0, y1 - y0)
            .extrude(z1 - z0))

ring_out = block(3, 3, -1, 120, 47, 3).edges("|Z").fillet(4.0)
ring_in = block(7, 7, -2, 116, 43, 4).edges("|Z").fillet(2.0)
body = body.cut(ring_out.cut(ring_in))

# ---------------- 4. dimpled texture in the recess floor ----------------
pts = []
for x in [9.0 + i * 7 for i in range(16)]:      # 9 .. 114  (long sides)
    pts += [(x, 5.0), (x, 45.0)]
for y in [11.0 + i * 7 for i in range(5)]:      # 11 .. 39  (short sides)
    pts += [(5.0, y), (118.0, y)]
dimples = (cq.Workplane("XY").pushPoints(pts).circle(1.0).extrude(2.0)
           .translate((0, 0, 2.0)))
body = body.cut(dimples)

result = body