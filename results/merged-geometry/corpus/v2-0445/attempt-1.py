import cadquery as cq

# ---------------- parameters (mm) ----------------
W = 500.0      # overall width  (X)
D = 220.0      # overall depth  (Y)
H = 90.0       # overall height (Z)
T = 6.0        # top plate / side panel thickness
R = 3.0        # fillet radius on all outer edges
HOLE_D = 40.0  # cable hole diameter
HOLE_Y = 75.0  # hole centre, 35 mm in from the back edge (back = +Y)

# ---------------- body: pi ("table") shaped cross-section in XZ, extruded along Y
pts = [
    (-W / 2, 0.0),
    (-W / 2, H),
    (W / 2, H),
    (W / 2, 0.0),
    (W / 2 - T, 0.0),
    (W / 2 - T, H - T),
    (-W / 2 + T, H - T),
    (-W / 2 + T, 0.0),
]
body = cq.Workplane("XZ").polyline(pts).close().extrude(D / 2, both=True)

# ---------------- 40 mm cable hole through the top plate
body = body.cut(
    cq.Workplane("XY").center(0, HOLE_Y).circle(HOLE_D / 2).extrude(H)
)

# ---------------- 3 mm fillets on every convex (outer) edge
def keep_edge(e):
    c = e.center()
    # concave edges of the open front/back cut-out (inner faces of side panels)
    if abs(abs(c.x) - (W / 2 - T)) < 0.1:
        return False
    # concave edges where the underside of the top meets the front/back faces
    if abs(c.z - (H - T)) < 0.1 and abs(c.y) > 100.0:
        return False
    # lower rim of the cable hole (leave a straight land so no knife edge)
    if abs(c.z - (H - T)) < 0.1 and abs(c.x) < 1.0 and abs(c.y - HOLE_Y) < 8.0:
        return False
    return True

sel = [e for e in body.val().Edges() if keep_edge(e)]
result = cq.Workplane(obj=body.val().fillet(R, sel))