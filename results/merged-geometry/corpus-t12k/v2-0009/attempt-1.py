import cadquery as cq

# ---- Coaster for a big mug ----------------------------------------------
OD           = 115.0   # overall diameter
POCKET_D     = 95.0    # recess diameter (fits mug bases up to ~95 mm)
HEIGHT       = 8.0     # overall thickness
POCKET_DEPTH = 3.5     # how deep the mug sits down
FLOOR_H      = HEIGHT - POCKET_DEPTH

R_BOTTOM   = 1.0       # bottom outer edge
R_OUT_TOP  = 1.5       # top outer edge
R_IN_TOP   = 1.2       # pocket lip edge
R_FLOOR    = 2.0       # pocket floor corner (easy to wipe clean)

# ---- revolved profile (x = radius, y = height) -------------------------
pts = [
    (0.0,          0.0),
    (OD / 2,       0.0),
    (OD / 2,       HEIGHT),
    (POCKET_D / 2, HEIGHT),
    (POCKET_D / 2, FLOOR_H),
    (0.0,          FLOOR_H),
]

body = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)


def edge_at(wp, pt):
    return wp.edges(cq.selectors.NearestToPointSelector(pt))


body = edge_at(body, (0.0, OD / 2, 0.0)).fillet(R_BOTTOM)
body = edge_at(body, (OD / 2, 0.0, HEIGHT)).fillet(R_OUT_TOP)
body = edge_at(body, (POCKET_D / 2, 0.0, HEIGHT)).fillet(R_IN_TOP)
body = edge_at(body, (POCKET_D / 2, 0.0, FLOOR_H)).fillet(R_FLOOR)

# ---- decorative grip groove around the top rim -------------------------
groove_r  = (OD / 2 + POCKET_D / 2) / 2.0
groove_w  = 1.2
groove_d  = 0.8

g_out = cq.Workplane("XY").workplane(offset=HEIGHT - groove_d).circle(groove_r + groove_w / 2).extrude(2.0)
g_in  = cq.Workplane("XY").workplane(offset=HEIGHT - groove_d).circle(groove_r - groove_w / 2).extrude(2.0)
body = body.cut(g_out.cut(g_in))

result = body