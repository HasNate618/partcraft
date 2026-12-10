import cadquery as cq
from cadquery.selectors import BoxSelector

# ---------------- parameters (mm) ----------------
PLATE_W, PLATE_H, PLATE_T = 40.0, 75.0, 5.0
HOLE_D, HOLE_GAP = 4.5, 55.0
CSK_D, CSK_A = 8.5, 90.0
ARM_LEN = 45.0          # forward reach from plate front face
BAR_W = 12.0            # arm / hook width in X
SEC = 5.0               # bar section
HOOK_H = 20.0           # upturned hook height
CB_D, CB_EACH = 5.0, 8.0   # crossbar dia, projection each side
CB_Y, CB_Z = 47.5, 6.0     # crossbar axis position

FRONT = PLATE_T + ARM_LEN          # 50
INNER = FRONT - SEC                # 45

def at(x, y, z, tol=0.7):
    return BoxSelector((x - tol, y - tol, z - tol), (x + tol, y + tol, z + tol))

# ---------------- back plate ----------------
plate = (
    cq.Workplane(cq.Plane(origin=(0, 0, 0), xDir=(1, 0, 0), normal=(0, 1, 0)))
    .rect(PLATE_W, PLATE_H)
    .extrude(PLATE_T)
    .edges("|Y")
    .fillet(6.0)
)

# countersunk screw holes, drilled from the front face (Y = PLATE_T)
front = cq.Workplane(cq.Plane(origin=(0, PLATE_T, 0), xDir=(1, 0, 0), normal=(0, 1, 0)))
holes = front.pushPoints([(0, HOLE_GAP / 2.0), (0, -HOLE_GAP / 2.0)]).cskHole(
    HOLE_D, CSK_D, CSK_A, depth=PLATE_T + 4.0
)
plate = plate.cut(holes)

# ---------------- arm + upturned hook (extruded YZ profile) ----------------
profile = [
    (2.0, -SEC / 2.0),          # start buried in the plate
    (FRONT, -SEC / 2.0),        # underside of arm to front
    (FRONT, HOOK_H),            # front face of upturn
    (INNER, HOOK_H),            # top of hook
    (INNER, SEC / 2.0),         # inner face of upturn
    (2.0, SEC / 2.0),           # top of arm back into plate
]

hook = cq.Workplane("YZ").polyline(profile).close().extrude(BAR_W)

# round the hook tip
hook = hook.edges(at(BAR_W / 2.0, INNER, HOOK_H)).edges(at(BAR_W / 2.0, FRONT, HOOK_H)).fillet(2.0)
# inner (concave) bend radius
hook = hook.edges(at(BAR_W / 2.0, INNER, SEC / 2.0)).fillet(4.0)
# outer (convex) bend radius
hook = hook.edges(at(BAR_W / 2.0, FRONT, -SEC / 2.0)).fillet(4.0)

hook = hook.translate((-BAR_W / 2.0, 0, 0))

# ---------------- crossbar ----------------
crossbar = (
    cq.Workplane("YZ", origin=(0, CB_Y, CB_Z))
    .circle(CB_D / 2.0)
    .extrude(CB_EACH, both=True)
    .translate((0, 0, 0))
)

# ---------------- assembly ----------------
result = plate.union(hook).union(crossbar)