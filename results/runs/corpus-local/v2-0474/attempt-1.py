import cadquery as cq

R = 4.0

# ---------------- core: one extruded cross-section (YZ plane), 200 mm wide ----------------
# y = depth (0 front -> 190 rear), z = height
prof = [
    (0.0,     0.0),
    (0.0,     23.0),    # front lip face, 15 mm above base
    (12.0,    23.0),    # lip top
    (12.0,    8.0),
    (78.0,    8.0),     # base top -> backrest front face bottom
    (112.83,  138.0),   # backrest top front (130 mm above base, 75 deg)
    (118.63,  136.45),  # backrest top back
    (84.21,   8.0),     # backrest back face at base top
    (110.0,   8.0),
    (110.0,   25.0),    # 25 mm deep rear foot step
    (190.0,   25.0),    # foot extends 80 mm behind base
    (190.0,   0.0),
]
core = (cq.Workplane("YZ").polyline(prof).close()
        .extrude(200.0).translate((-100.0, 0.0, 0.0)))

# ---------------- 6 mm side walls, 15 mm tall, lip to backrest ----------------
wall = [(6.0, 4.0), (6.0, 23.0), (85.12, 23.0), (80.03, 4.0)]
w1 = cq.Workplane("YZ").polyline(wall).close().extrude(6.0).translate((-100.0, 0.0, 0.0))
w2 = w1.translate((194.0, 0.0, 0.0))

body = core.union(w1).union(w2)


def sf(wp, sel, r=R):
    try:
        return wp.edges(sel).fillet(r)
    except Exception:
        return wp


# 4 mm fillets on the four outer vertical corners
body = sf(body, cq.selectors.BoxSelector((-101, -1, -1), (-99, 1, 24)))
body = sf(body, cq.selectors.BoxSelector((99, -1, -1), (101, 1, 24)))
body = sf(body, cq.selectors.BoxSelector((-101, 189, -1), (-99, 191, 26)))
body = sf(body, cq.selectors.BoxSelector((99, 189, -1), (101, 191, 26)))

# 4 mm fillet on the lip top front edge and the rear foot top back edge
body = sf(body, cq.selectors.BoxSelector((-101, -0.6, 22.4), (101, 0.6, 23.6)))
body = sf(body, cq.selectors.BoxSelector((-101, 189.4, 24.4), (101, 190.6, 25.6)))

# ---------------- 10 mm cable slot through lip and base ----------------
slot = cq.Workplane("XY").box(10.0, 52.0, 32.0).translate((0.0, 24.0, 14.0))
body = body.cut(slot)

result = body