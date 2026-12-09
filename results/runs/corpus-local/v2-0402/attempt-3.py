import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
BASE_W, BASE_D, BASE_H = 132.0, 102.0, 9.0
POST_R1, POST_R2 = 18.0, 12.5      # cone radii bottom / top
POST_TOP_Z = 200.0
SADDLE_W = 26.0                    # thickness of the headband saddle (Y)
RO, RI, ZC = 58.0, 44.0, 152.0     # saddle outer / inner radius, arc centre height
A1, A2 = 12.0, 168.0               # arc sweep angles (deg)

# ---------------- base ----------------
base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_H)
    .edges("|Z")
    .fillet(22.0)
)
base = base.faces(">Z").edges().fillet(2.0)     # soft top rim
base = base.faces("<Z").edges().chamfer(1.0)    # elephant-foot relief

# ---------------- tapered post ----------------
post = (
    cq.Workplane("XY")
    .workplane(offset=BASE_H - 2.0)
    .circle(POST_R1)
    .workplane(offset=POST_TOP_Z - (BASE_H - 2.0))
    .circle(POST_R2)
    .loft()
)

# ---------------- curved saddle (headband rest) ----------------
def pol(r, a):
    return (r * math.cos(math.radians(a)), ZC + r * math.sin(math.radians(a)))

saddle = (
    cq.Workplane("XZ")
    .moveTo(*pol(RI, A1))
    .lineTo(*pol(RO, A1))
    .threePointArc(pol(RO, 90.0), pol(RO, A2))
    .lineTo(*pol(RI, A2))
    .threePointArc(pol(RI, 90.0), pol(RI, A1))
    .close()
    .extrude(SADDLE_W / 2.0, both=True)
)
saddle = saddle.faces(">Y").edges().fillet(3.5)
saddle = saddle.faces("<Y").edges().fillet(3.5)

stand = base.union(post).union(saddle)

# smooth the post-to-base junction
root_edges = stand.edges(cq.selectors.BoxSelector((-30, -30, 8.0), (30, 30, 9.6)))
print("root fillet edge count:", len(root_edges.vals()))
stand = root_edges.fillet(5.0)

result = stand