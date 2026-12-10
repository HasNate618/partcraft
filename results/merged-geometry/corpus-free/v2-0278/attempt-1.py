import cadquery as cq

# ------------------------------------------------------------------
# Paint water cup: 85 mm OD, 100 mm tall, 3 mm walls, 4 mm floor,
# internal 10 mm raised brush-rest ridge at 20 mm below the rim,
# 5 mm rim lip, closed base.
# ------------------------------------------------------------------
R_OUT = 42.5          # 85 mm outside diameter
R_IN = 39.5           # 3 mm wall
H = 100.0
FLOOR = 4.0
LIP_OUT = 5.0
LIP_H = 5.0

# ---------------- main revolved body ----------------
prof = [
    (0.0, 0.0),
    (R_OUT, 0.0),
    (R_OUT, H - LIP_H),
    (R_OUT + LIP_OUT, H),      # 45 deg flared rim lip
    (R_IN, H),
    (R_IN, FLOOR),
    (0.0, FLOOR),
]
wire = cq.Workplane("XZ").polyline(prof).close().wire().val()
body = cq.Workplane().add(
    cq.Solid.makeRevolve(wire, [], 360.0, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
)

# soften the outside bottom edge and the inner floor corner
body = body.edges(cq.selectors.BoxSelector((-50, -50, -1.0), (50, 50, 1.0))).fillet(2.0)
body = body.edges(
    cq.selectors.BoxSelector((-50, -50, FLOOR - 0.9), (50, 50, FLOOR + 0.9))
).fillet(2.0)

# ---------------- internal brush-rest ridge ----------------
# flat ledge face 10 mm in from the inner wall, top of ridge 20 mm below rim
RIDGE_FACE_X = R_IN - 10.0          # 29.5 -> 10 mm protrusion
RIDGE_TOP_Z = H - 20.0              # 80 -> 20 mm below the rim
ridge_prof = [
    (RIDGE_FACE_X, RIDGE_TOP_Z),
    (42.0, RIDGE_TOP_Z),
    (42.0, 45.0),
    (40.0, 45.0),
    (RIDGE_FACE_X, 55.5),   # 45 deg self-supporting underside
]
ridge = cq.Workplane("XZ").polyline(ridge_prof).close().extrude(16.0)
ridge = ridge.union(ridge.mirror("XZ"))          # +/- 16 mm wide, symmetric
trim = cq.Workplane("XY").workplane(offset=40.0).circle(41.0).extrude(60.0)
ridge = ridge.intersect(trim)                    # keep it inside the outer wall

result = body.union(ridge)