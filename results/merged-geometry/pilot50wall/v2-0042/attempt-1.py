import cadquery as cq

# ---------------- dimensions (mm) ----------------
FLANGE_DIA = 60.0
FLANGE_THK = 4.0
RIM_ROUND  = 1.0

STEM_DIA   = 3.0
STEM_LEN   = 5.0

DOME_DIA   = 50.0
DOME_R     = DOME_DIA / 2.0     # true hemisphere -> dome depth = 25 mm

NECK_R     = 1.0                # blend radius where the stem meets flange / dome

HOLE_DIA   = 4.0
HOLE_OFF   = 26.0               # radial position of the two screw holes

Z_FLANGE_TOP = FLANGE_THK
Z_DOME_BASE  = FLANGE_THK + STEM_LEN

# ---------------- flange (60 dia x 4 thick) ----------------
flange = cq.Workplane("XY").circle(FLANGE_DIA / 2.0).extrude(FLANGE_THK)

# ---------------- stem (3 mm dia, runs 1 mm into flange and dome) ----------------
stem = (
    cq.Workplane("XY")
    .workplane(offset=Z_FLANGE_TOP - 1.0)
    .circle(STEM_DIA / 2.0)
    .extrude(STEM_LEN + 2.0)
)

# ---------------- dome: upper half of a 50 mm sphere ----------------
sph = cq.Workplane("XY").sphere(DOME_R).translate((0, 0, Z_DOME_BASE))
keeper = (
    cq.Workplane("XY")
    .workplane(offset=Z_DOME_BASE)
    .circle(DOME_R + 2.0)
    .extrude(DOME_R + 2.0)
)
dome = sph.intersect(keeper)

body = flange.union(stem).union(dome)


# ---------------- helpers ----------------
def circle_edges(wp, z, radius, ztol=0.05, rtol=0.05):
    """All circular edges of the given radius lying at height z."""
    out = []
    for e in wp.edges().vals():
        if e.geomType() != "CIRCLE":
            continue
        try:
            r = e.radius()
        except Exception:
            continue
        c = e.Center()
        if abs(c.z - z) < ztol and abs(r - radius) < rtol:
            out.append(e)
    return out


def blend(wp, z, radius, fillet_r):
    es = circle_edges(wp, z, radius)
    if es:
        return wp.fillet(fillet_r, es)
    return wp


# ---------------- round the two stem junctions ----------------
body = blend(body, Z_FLANGE_TOP, STEM_DIA / 2.0, NECK_R)
body = blend(body, Z_DOME_BASE,  STEM_DIA / 2.0, NECK_R)

# ---------------- soften the flange rim ----------------
body = blend(body, FLANGE_THK, FLANGE_DIA / 2.0, RIM_ROUND)

# ---------------- two 4 mm screw holes at 180 deg ----------------
holes = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .pushPoints([(-HOLE_OFF, 0.0), (HOLE_OFF, 0.0)])
    .circle(HOLE_DIA / 2.0)
    .extrude(FLANGE_THK + 2.0)
)
body = body.cut(holes)

result = body