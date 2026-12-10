import cadquery as cq

# --- overall parameters -------------------------------------------------
L, W, H = 210.0, 130.0, 75.0          # bin envelope (mm)
WALL, FLOOR = 2.5, 3.0
R_OUT = 16.0
R_IN = R_OUT - WALL

TOWER_T = 10.0                        # centre handle wall thickness
TOWER_TOP = 182.0
DIV_T, DIV_TOP, DIV_X = 3.0, 63.0, 55.0

INNER_W = W - 2 * WALL                # 125
SPAN = INNER_W + 3                    # plates bite 1.5 mm into each side wall

# --- outer shell --------------------------------------------------------
blank = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(R_OUT)
cavity = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .rect(L - 2 * WALL, INNER_W).extrude(H + 10)
    .edges("|Z").fillet(R_IN)
)
body = blank.cut(cavity)

# --- centre handle wall + compartment dividers --------------------------
tower = cq.Workplane("XY").rect(TOWER_T, SPAN).extrude(TOWER_TOP)
body = body.union(tower)

for dx in (-DIV_X, DIV_X):
    body = body.union(cq.Workplane("XY").center(dx, 0).rect(DIV_T, SPAN).extrude(DIV_TOP))

# --- handle cut-out (45deg+ shoulders = self supporting) ----------------
hole = (
    cq.Workplane("YZ").workplane(offset=-(TOWER_T / 2 + 3))
    .polyline([(-38, 96), (38, 96), (38, 116), (6, 152), (-6, 152)])
    .close().extrude(TOWER_T + 6)
)
body = body.cut(hole)

# --- drainage holes in every pocket floor -------------------------------
pts = []
for cx in (-79.5, -29.25, 29.25, 79.5):
    for sx in (-11, 11):
        for sy in (-38, 38):
            pts.append((cx + sx, sy))
body = body.cut(cq.Workplane("XY").pushPoints(pts).circle(3.0).extrude(FLOOR + 2))

# --- soften the carry grip ----------------------------------------------
try:
    body = (
        body.edges(cq.selectors.BoxSelector(
            (-TOWER_T / 2 - 2, -70, TOWER_TOP - 1.0),
            (TOWER_T / 2 + 2, 70, TOWER_TOP + 1.0)))
        .fillet(2.0)
    )
except Exception:
    pass

class OuterRim(cq.selectors.Selector):
    """horizontal edges lying on the outer profile at rim height"""
    def filter(self, objectlist):
        keep = []
        for e in objectlist:
            bb = e.BoundingBox()
            if abs(bb.zmin - H) < 0.05 and abs(bb.zmax - H) < 0.05:
                if (bb.xmax > L / 2 - 1 or bb.xmin < -(L / 2 - 1)
                        or bb.ymax > W / 2 - 1 or bb.ymin < -(W / 2 - 1)):
                    keep.append(e)
        return keep


try:
    body = body.edges(OuterRim()).fillet(1.0)
except Exception:
    pass

result = body