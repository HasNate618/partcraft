import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 70.0    # clip length along the bag edge (Y)
D       = 32.0    # how far the clip reaches over the folded bag (X)
tj      = 2.6     # jaw wall thickness
gap     = 2.8     # free slot between the jaws
bw      = 3.4     # back / spine wall thickness
H       = 2*tj + gap
z_bot   = tj          # top face of lower jaw
z_top   = tj + gap    # underside of upper jaw
t_flex  = 1.5     # thickness of the flexure zone at the upper jaw root
flex_l  = 10.0
tooth_h = 0.7

def prism_xz(pts, y0, y1):
    """closed polygon in the global XZ plane, extruded from y0 to y1"""
    return (cq.Workplane("XY")
            .polyline([(p[0], p[1]) for p in pts]).close()
            .extrude(y1 - y0)
            .rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((0, y1, 0)))

# ---------------- main body ----------------
lower = cq.Workplane("XY").box(D, L, tj, centered=False)
spine = cq.Workplane("XY").box(bw, L, H, centered=False)
upper = (cq.Workplane("XY").box(D - bw, L, tj, centered=False)
         .translate((bw, 0, z_top)))

# thin the root of the upper jaw -> compliant flexure (spring)
upper = upper.cut(cq.Workplane("XY")
                  .box(flex_l + 0.02, L + 6, tj + 1, centered=False)
                  .translate((bw - 0.01, -3, z_top + t_flex)))

clip = lower.union(spine).union(upper)

# ---------------- teeth on the upper jaw (ramp toward the mouth) ----------------
for x0 in (15.0, 20.0, 25.0):
    clip = clip.union(prism_xz([(x0, z_top - tooth_h), (x0 + 1.8, z_top), (x0, z_top)],
                               5.0, L - 5.0))

# ---------------- teeth on the lower jaw (staggered) ----------------
for x0 in (17.5, 22.5):
    clip = clip.union(prism_xz([(x0, z_bot), (x0, z_bot + tooth_h), (x0 + 1.8, z_bot)],
                               5.0, L - 5.0))

# ---------------- funnel / lead-in at the mouth ----------------
clip = clip.cut(prism_xz([(D - 6.0, z_top), (D + 2.0, z_top + 1.8), (D + 2.0, z_top)],
                         -1.0, L + 1.0))
clip = clip.cut(prism_xz([(D - 6.0, z_bot), (D + 2.0, z_bot - 1.8), (D + 2.0, z_bot)],
                         -1.0, L + 1.0))

# ---------------- soften the rear vertical corners ----------------
clip = clip.edges("|Z").edges(
    cq.selectors.BoxSelector((-1.0, -1.0, -1.0), (1.6, L + 1.0, H + 1.0))).fillet(3.0)

result = clip.clean()