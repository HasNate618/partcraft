import cadquery as cq
from cadquery import selectors

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_H = 140.0, 150.0, 16.0
CORNER_R = 18.0
TOP_EDGE_R = 3.0

INNER_HALF = 38.0        # half of the 76 mm cradle gap
WALL_T = 14.0
WALL_H = 104.0
BACK_Y = -75.0
FRONT_CUT_Y = 10.0
FRONT_WALL_H = 72.0

WELL_W, WELL_D, WELL_R = 72.0, 86.0, 8.0
WELL_CY = -6.0
WELL_Z0 = 3.0

# ---------------- helper selectors ----------------
class VertEdges(selectors.Selector):
    """vertical edges whose mid-point matches one of the given XY locations"""

    def __init__(self, pts, tol=2.0, zmin=1.0):
        self.pts = pts
        self.tol = tol
        self.zmin = zmin

    def filter(self, objectList):
        out = []
        for e in objectList:
            c = e.Center()
            if c.z < self.zmin:
                continue
            for (x, y) in self.pts:
                if abs(c.x - x) < self.tol and abs(c.y - y) < self.tol:
                    out.append(e)
                    break
        return out


class UpperEdges(selectors.Selector):
    """all edges whose mid-point lies above zmin"""

    def __init__(self, zmin):
        self.zmin = zmin

    def filter(self, objectList):
        return [e for e in objectList if e.Center().z > self.zmin]


# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BASE_W, BASE_D, BASE_H, centered=(True, True, False))
    .edges("|Z").fillet(CORNER_R)
    .faces(">Z").edges().fillet(TOP_EDGE_R)
)

# ---------------- battery well ----------------
well = (
    cq.Workplane("XY")
    .workplane(offset=WELL_Z0)
    .center(0, WELL_CY)
    .rect(WELL_W, WELL_D)
    .extrude(BASE_H - WELL_Z0)
    .edges("|Z").fillet(WELL_R)
)
base = base.cut(well)

# lead-in chamfer around the well opening
well_box = selectors.BoxSelector(
    (-WELL_W / 2 - 3, WELL_CY - WELL_D / 2 - 3, BASE_H - 5),
    (WELL_W / 2 + 3, WELL_CY + WELL_D / 2 + 3, BASE_H + 5),
)
base = base.faces(">Z").edges(well_box).chamfer(3.0)

# ---------------- bench mounting holes ----------------
holes = (
    cq.Workplane("XY")
    .workplane(offset=BASE_H)
    .pushPoints([(-52, 52), (52, 52)])
    .circle(2.75)
    .extrude(-(BASE_H + 2))
)
base = base.cut(holes)

# ---------------- upright cradle walls ----------------
wall_pts = [
    (-BASE_W / 2, BACK_Y),
    (BASE_W / 2, BACK_Y),
    (BASE_W / 2, FRONT_CUT_Y),
    (INNER_HALF, FRONT_CUT_Y),
    (INNER_HALF, BACK_Y + WALL_T),
    (-INNER_HALF, BACK_Y + WALL_T),
    (-INNER_HALF, FRONT_CUT_Y),
    (-BASE_W / 2, FRONT_CUT_Y),
]
wall = cq.Workplane("XY").polyline(wall_pts).close().extrude(WALL_H)

# sloping down of the wall towards the open front
slope_pts = [
    (-25.0, WALL_H),
    (FRONT_CUT_Y, FRONT_WALL_H),
    (200.0, FRONT_WALL_H),
    (200.0, WALL_H + 60.0),
    (-25.0, WALL_H + 60.0),
]
slope_cut = (
    cq.Workplane("YZ", origin=(-150.0, 0.0, 0.0))
    .polyline(slope_pts)
    .close()
    .extrude(300.0)
)
wall = wall.cut(slope_cut)

# rear corners follow the base corner radius so the wall sits flush
wall = wall.edges(
    VertEdges([(BASE_W / 2, BACK_Y), (-BASE_W / 2, BACK_Y)])
).fillet(CORNER_R)

# soften the front / tip vertical corners
wall = wall.edges(
    VertEdges(
        [
            (BASE_W / 2, FRONT_CUT_Y),
            (-BASE_W / 2, FRONT_CUT_Y),
            (INNER_HALF, FRONT_CUT_Y),
            (-INNER_HALF, FRONT_CUT_Y),
            (INNER_HALF, BACK_Y + WALL_T),
            (-INNER_HALF, BACK_Y + WALL_T),
        ]
    )
).fillet(6.0)

# soften the upper rims
wall = wall.edges(UpperEdges(60.0)).fillet(4.0)

# ---------------- combine ----------------
result = base.union(wall)