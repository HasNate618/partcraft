import cadquery as cq

D_OUT   = 160.0   # outer diameter
H       = 20.0    # overall height (lip)
WALL    = 2.5     # side wall
FLOOR   = 4.0     # floor thickness
D_ISL   = 70.0    # island diameter
ISL_H   = 10.0    # island height above channel floor
ISL_TOP = FLOOR + ISL_H   # 14 mm

# --- body: outside shell, hollowed to leave floor + wall ---
body = cq.Workplane("XY").circle(D_OUT / 2).extrude(H)
body = body.cut(
    cq.Workplane("XY")
      .workplane(offset=FLOOR)
      .circle(D_OUT / 2 - WALL)
      .extrude(H - FLOOR + 1)
)

# --- central raised island (fused to the floor) ---
body = body.union(
    cq.Workplane("XY").circle(D_ISL / 2).extrude(ISL_TOP)
)

def ring_at(wp, z, tol=0.5):
    return wp.edges(cq.selectors.BoxSelector(
        (-D_OUT, -D_OUT, z - tol), (D_OUT, D_OUT, z + tol)))

# outer bottom edge
body = ring_at(body, 0.0).fillet(3.0)
# rounded rim (both top circles of the 2.5 mm wall)
body = ring_at(body, H).fillet(1.0)
# island top edge
body = ring_at(body, ISL_TOP).fillet(2.0)
# inside floor junctions (wall-to-floor and island-to-floor)
body = ring_at(body, FLOOR).fillet(1.5)

result = body.solids()