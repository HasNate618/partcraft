import cadquery as cq

# ---------------- key dimensions (mm) ----------------
R_BASE     = 37.0    # outer radius at the very bottom
R_BODY_TOP = 45.0    # outer radius where the rim flare begins
Z_BODY_TOP = 72.0
R_RIM      = 50.0    # outer radius at the rim  -> OD 100
R_IN_TOP   = 44.0    # inner radius at rim   -> 6 mm thick lip
Z_TOP      = 90.0    # overall height
R_IN_BOT   = 34.0    # inner radius at floor level
Z_FLOOR    = 10.0    # interior floor  (4 mm thick base)
Z_RECESS   = 6.0     # underside of floor = top of foot ring
R_RECESS   = 29.0    # foot-ring inner radius (recess under base, dia 58)

# closed half-section profile in the XZ plane, revolved about Z
profile = [
    (0.0,       Z_RECESS),   # centre of the recess ceiling
    (R_RECESS,  Z_RECESS),   # out to the foot-ring inner wall
    (R_RECESS,  0.0),        # down to the build plate
    (R_BASE,    0.0),        # base ring
    (R_BODY_TOP, Z_BODY_TOP),# gentle body taper
    (R_RIM,     Z_TOP),      # rim flare
    (R_IN_TOP,  Z_TOP),      # flat rim top (6 mm wide)
    (R_IN_BOT,  Z_FLOOR),    # one straight inner taper: walls 4 -> 6 mm
    (0.0,       Z_FLOOR),    # interior floor
]

pot = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# soften the rim edges (top outer + top inner circles)
pot = pot.edges(cq.selectors.BoxSelector((-51, -51, 89.0), (51, 51, 90.1))).fillet(1.8)

# soften the outer bottom edge so the first layer lifts off cleanly
pot = pot.edges(cq.selectors.BoxSelector((-38, -38, -0.1), (38, 38, 0.1))).fillet(1.0)

# ---------------- drainage ----------------
drains = [
    (0.0,   0.0,    7.0),    # central 14 mm hole
    (22.0,  0.0,    2.5),
    (-11.0, 19.05,  2.5),
    (-11.0, -19.05, 2.5),
]
for x, y, r in drains:
    pot = pot.cut(
        cq.Workplane("XY").workplane(offset=Z_RECESS - 2.0)
        .pushPoints([(x, y)]).circle(r).extrude(12.0)
    )

result = pot