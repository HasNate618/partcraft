import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 70.0    # clip length along the bag edge (Y)
D       = 32.0    # reach of the clip over the folded bag (X)
tj      = 2.6     # jaw wall thickness
gap     = 2.8     # free slot between the jaws
bw      = 3.4     # spine (back) wall thickness
H       = 2*tj + gap
z_bot   = tj            # top face of the lower jaw
z_top   = tj + gap      # underside of the upper jaw
t_flex  = 1.5     # thickness of the compliant flexure at the jaw root
flex_l  = 10.0
tooth_h = 0.7

def prism_xz(pts, y0, y1):
    """closed polygon given in global (X,Z), extruded from y0 to y1"""
    return (cq.Workplane("XY")
            .polyline(pts).close()
            .extrude(y1 - y0)
            .rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((0, y1, 0)))

class RearVertical(cq.selectors.Selector):
    """vertical edges sitting on the back face (x = 0)"""
    def filter(self, objectList):
        out = []
        for e in objectList:
            if not isinstance(e, cq.Edge):
                continue
            bb = e.BoundingBox()
            if abs(bb.xlen) < 1e-6 and abs(bb.ylen) < 1e-6 and abs(bb.xmin) < 0.5:
                out.append(e)
        return out

# ---------------- C-section body in one extrusion ----------------
clip = prism_xz([(0, 0), (D, 0), (D, z_bot), (bw, z_bot),
                 (bw, z_top), (D, z_top), (D, H), (0, H)], 0.0, L)

# ---------------- compliant flexure: thin the root of the upper jaw ----------------
clip = clip.cut(cq.Workplane("XY").box(flex_l + 0.02, L + 6, tj, centered=False)
                .translate((bw - 0.01, -3, z_top + t_flex)))

# ---------------- one-way grip teeth ----------------
for x0 in (15.0, 20.0, 25.0):          # upper jaw, ramp facing the mouth
    clip = clip.union(prism_xz([(x0, z_top + 0.4), (x0, z_top - tooth_h),
                                (x0 + 0.3, z_top - tooth_h),
                                (x0 + 1.8, z_top + 0.4)], 5.0, L - 5.0))
for x0 in (17.5, 22.5):                # lower jaw, staggered
    clip = clip.union(prism_xz([(x0, z_bot - 0.4), (x0, z_bot + tooth_h),
                                (x0 + 0.3, z_bot + tooth_h),
                                (x0 + 1.8, z_bot - 0.4)], 5.0, L - 5.0))

# ---------------- lead-in funnel at the mouth ----------------
clip = clip.cut(prism_xz([(D - 6.0, z_top), (D + 2.0, z_top + 1.8),
                          (D + 2.0, z_top)], -1.0, L + 1.0))
clip = clip.cut(prism_xz([(D - 6.0, z_bot), (D + 2.0, z_bot - 1.8),
                          (D + 2.0, z_bot)], -1.0, L + 1.0))

# ---------------- soften the rear corners ----------------
clip = clip.edges(RearVertical()).fillet(3.0)

result = clip.clean()