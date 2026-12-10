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
EMBED   = 0.5       # foot overlap into base for a clean fuse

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

# ---------------- four feet projecting below the base ----------------
for i in range(4):
    foot = (cq.Workplane("XY", origin=(R_FOOT, 0.0, EMBED))
            .rect(FOOT_L, FOOT_W)
            .extrude(-(FOOT_P + EMBED))
            .rotate((0, 0, 0), (0, 0, 1), 90.0 * i))
    body = body.union(foot)

# ---------------- fillet every edge ----------------
result = body.edges().fillet(FILLET)