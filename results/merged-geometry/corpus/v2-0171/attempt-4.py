import math
import cadquery as cq

# ---------------- dimensions (mm) ----------------
OUTER_D = 140.0     # overall outer diameter
INNER_D = 110.0     # rim ring bore (pot seat)
RIM_T   = 3.0       # rim wall thickness
RIM_H   = 18.0      # rim height above the base floor
BASE_T  = 4.0       # base plate thickness
HOLE_D  = 6.0       # central drainage hole
FOOT_W  = 10.0      # foot width (tangential)
FOOT_L  = 16.0      # foot length (radial)
FOOT_P  = 3.0       # foot projection below base
FILLET  = 1.0       # global edge fillet
FOOT_C  = 2.5       # foot corner rounding
EMBED   = 0.5       # foot overlap into base for a clean fuse

OR     = OUTER_D / 2.0
IR     = INNER_D / 2.0
RIM_OR = IR + RIM_T
HR     = HOLE_D / 2.0
R_FOOT = RIM_OR

def try_fillet(shape, edges, r):
    """Fillet a group of edges; if that fails, fall back to one edge at a time."""
    edges = list(edges)
    if not edges:
        return shape, 0
    try:
        return shape.fillet(r, edges), 0
    except Exception:
        pass
    failed = 0
    for e in edges:
        try:
            shape = shape.fillet(r, [e])
        except Exception:
            failed += 1
    return shape, failed

def single_solid(shp):
    ss = shp.Solids().vals()
    return ss[0] if len(ss) == 1 else shp

problems = []

# ---------------- saucer body (revolved profile) ----------------
prof = [(HR, 0.0), (OR, 0.0), (OR, BASE_T), (RIM_OR, BASE_T),
        (RIM_OR, BASE_T + RIM_H), (IR, BASE_T + RIM_H), (IR, BASE_T), (HR, BASE_T)]
solid = cq.Workplane("XZ").polyline(prof).close().revolve(360.0, (0, 0, 0), (0, 0, 1)).val()

rings = [e for e in solid.edges().vals() if e.geomType() == "CIRCLE"]
solid, nf = try_fillet(solid, rings, FILLET)
if nf:
    problems.append(("body rings failed", nf))

# ---------------- four feet projecting below the base ----------------
for i in range(4):
    fs = (cq.Workplane("XY", origin=(R_FOOT, 0.0, EMBED))
          .rect(FOOT_L, FOOT_W)
          .extrude(-(FOOT_P + EMBED))).val()

    vert = [e for e in fs.edges().vals() if abs(e.tangentAt(0.5).z) > 0.99]
    fs, nf = try_fillet(fs, vert, FOOT_C)
    if nf:
        problems.append(("foot corners", i, nf))

    bottom = [e for e in fs.edges().vals() if abs(e.Center().z + FOOT_P) < 1e-6]
    fs, nf = try_fillet(fs, bottom, FILLET)
    if nf:
        problems.append(("foot bottom", i, nf))

    foot_wp = cq.Workplane("XY").newObject([fs]).rotate((0, 0, 0), (0, 0, 1), 90.0 * i)
    fused = cq.Workplane("XY").newObject([solid]).union(foot_wp).val()
    solid = single_solid(fused)

# ---------------- blend concave junctions where feet meet the base underside ----------------
def junction_edges(shp):
    out = []
    for e in shp.edges().vals():
        c = e.Center()
        r = math.hypot(c.x, c.y)
        if abs(c.z) < 0.01 and 45.0 < r < 68.0:
            out.append(e)
    return out

solid, nf = try_fillet(solid, junction_edges(solid), FILLET)
if nf:
    problems.append(("junction loops failed", nf))

if problems:
    raise Exception("FILLET PROBLEMS: " + repr(problems))

result = cq.Workplane("XY").newObject([solid])