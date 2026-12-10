import cadquery as cq
import math

W = 190.0          # overall width  (Y)
D = 115.0          # overall depth  (X)
T = 8.0            # plate thickness

A = (45.0, 8.0)    # bottom of the reading slope
B = (108.0, 158.0) # top of the reading slope  -> ~67 deg from horizontal


def xz_prism(pts, thk, y0):
    """Extrude a closed XZ polygon by `thk` in +Y, starting at y0."""
    return (cq.Workplane("XZ")
            .polyline(pts).close()
            .extrude(thk)
            .translate((0.0, y0 + thk, 0.0)))


# ---------------------------------------------------------------- base plate
base = (cq.Workplane("XY").box(D, W, T, centered=(False, False, False))
        .edges("|Z").edges("<X").fillet(14))

# ------------------------------------------------------------ side gussets
gpts = [A, (B[0], A[1]), B]
g1 = xz_prism(gpts, T, 0.0)
g2 = xz_prism(gpts, T, W - T)

# ------------------------------------------------------- sloped back panel
dx, dz = B[0] - A[0], B[1] - A[1]
L = math.hypot(dx, dz)
ux, uz = dx / L, dz / L
px, pz = -uz, ux            # perpendicular, points forward / up
h = T / 2.0
ppts = [(A[0] + h * px, A[1] + h * pz), (B[0] + h * px, B[1] + h * pz),
        (B[0] - h * px, B[1] - h * pz), (A[0] - h * px, A[1] - h * pz)]
panel = xz_prism(ppts, W, 0.0)
# keep the panel flush with the back edge of the gussets
clip = (cq.Workplane("XY").box(600, W + 200, 600, centered=(False, False, False))
        .translate((-600 + B[0], -100, -200)))
panel = panel.intersect(clip)

# ------------------------------------------------------------- bottom lip
lip = (cq.Workplane("XY").box(12, 126, 24, centered=(False, False, False))
       .translate((33, 32, 8)))

# ------------------------------------------------- springy page-holder arms
apts = [(10.0, 8.0), (20.66, 8.0), (42.5, 60.0), (75.46, 98.0),
        (72.70, 99.16), (38.81, 61.55)]
arm1 = xz_prism(apts, 16.0, 10.0)
arm2 = xz_prism(apts, 16.0, W - 26.0)

result = (base.union(g1).union(g2).union(panel)
          .union(lip).union(arm1).union(arm2))