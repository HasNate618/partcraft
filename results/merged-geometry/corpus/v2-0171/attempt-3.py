import cadquery as cq

# ---------------- dimensions (mm) ----------------
OUTER_D = 140.0     # overall outer diameter of the saucer
INNER_D = 110.0     # inner diameter of the rim ring (pot seat)
RIM_T   = 3.0       # rim wall thickness
RIM_H   = 18.0      # rim height above the base floor
BASE_T  = 4.0       # base plate thickness
HOLE_D  = 6.0       # central drainage hole
FOOT_W  = 10.0      # foot width (tangential)
FOOT_L  = 16.0      # foot length (radial)
FOOT_P  = 3.0       # foot projection below the base
FILLET  = 1.0       # edge fillet radius
FOOT_CORNER = 2.5   # foot corner rounding
EMBED   = 0.5       # foot overlap into the base for a clean fuse

OR      = OUTER_D / 2.0        # 70.0
IR      = INNER_D / 2.0        # 55.0
RIM_OR  = IR + RIM_T           # 58.0 rim outer radius
HR      = HOLE_D / 2.0         # 3.0
R_FOOT  = RIM_OR               # feet centred under the rim wall

# ---------------- saucer body as a revolved profile ----------------
prof = [
    (HR, 0.0),
    (OR, 0.0),
    (OR, BASE_T),
    (RIM_OR, BASE_T),
    (RIM_OR, BASE_T + RIM_H),
    (IR, BASE_T + RIM_H),
    (IR, BASE_T),
    (HR, BASE_T),
]
body = (cq.Workplane("XZ")
        .polyline(prof).close()
        .revolve(360.0, (0, 0, 0), (0, 0, 1)))

# round every revolved edge (seam lines are LINE type, so excluded)
body = body.edges("%CIRCLE").fillet(FILLET)

# ---------------- four feet projecting below the base ----------------
for i in range(4):
    foot = (cq.Workplane("XY", origin=(R_FOOT, 0.0, EMBED))
            .rect(FOOT_L, FOOT_W)
            .extrude(-(FOOT_P + EMBED))
            .edges("|Z").fillet(FOOT_CORNER)                 # round vertical corners
            .edges(lambda e: abs(e.Center().z + FOOT_P) < 0.05)
            .fillet(FILLET)                                  # round bottom rim
            .rotate((0, 0, 0), (0, 0, 1), 90.0 * i))
    body = body.union(foot)

# ---------------- blend the concave junction feet / base underside ----------------
def is_junction(e):
    c = e.Center()
    r = (c.x ** 2 + c.y ** 2) ** 0.5
    return abs(c.z) < 0.01 and 45.0 < r < 68.0

result = body.edges(is_junction).fillet(FILLET)