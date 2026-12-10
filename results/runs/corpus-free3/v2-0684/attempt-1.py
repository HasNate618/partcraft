import cadquery as cq
from cadquery import Selector

# ---------------------------------------------------------------- parameters (mm)
floor_t  = 5.0    # floor thickness
rim_h    = 42.0   # finished height of the cup wall
r_out_b  = 44.0   # outer radius at the base
r_out_t  = 42.0   # outer radius at the rim (slight draft)
r_in     = 39.0   # inner wall radius  -> cord sits in a 15 mm wide annulus
r_core   = 24.0   # centre post radius (48 mm core = safe bend radius for a cord)
post_h   = 40.0   # post height (2 mm below the rim)
r_bore   = 9.0    # decorative / material-saving through bore
cord_d   = 6.5    # assumed hair-dryer cord diameter
notch_w  = 8.0
notch_d  = 11.0

# ---------------------------------------------------------------- solid of revolution
pts = [(r_bore, 0.0), (r_out_b, 0.0), (r_out_t, rim_h), (r_in, rim_h),
       (r_in, floor_t), (r_core, floor_t), (r_core, post_h), (r_bore, post_h)]

body = (cq.Workplane("XZ")
        .polyline(pts).close()
        .revolve(360, (0, 0, 0), (0, 0, 1)))


def axis_circle(r, z, tol=0.4):
    """Edge selector: full circle of radius r lying in plane z, centred on the Z axis."""
    class S(Selector):
        def filter(self, objs):
            out = []
            for e in objs:
                bb = e.BoundingBox()
                if (abs(bb.xmax - r) < tol and abs(bb.ymax - r) < tol
                        and abs(bb.zmin - z) < tol and abs(bb.zmax - z) < tol):
                    out.append(e)
            return out
    return S()


# ---------------------------------------------------------------- soften every corner
for r, z, rad in [(r_out_b, 0.0, 2.0),      # base sitting on the bed
                  (r_in, floor_t, 3.0),     # cord-friendly inner floor fillets
                  (r_core, floor_t, 3.0),
                  (r_core, post_h, 1.5),    # post top
                  (r_bore, post_h, 1.5),
                  (r_bore, 0.0, 0.8),
                  (r_in, rim_h, 1.2),       # rim
                  (r_out_t, rim_h, 1.2)]:
    body = body.edges(axis_circle(r, z)).fillet(rad)

# ---------------------------------------------------------------- cord end notches
for ang in (0.0, 180.0):
    n = (cq.Workplane("XY").box(20.0, notch_w, 18.0)
         .translate((40.0, 0.0, (rim_h - notch_d) + 9.0))
         .rotate((0, 0, 0), (0, 0, 1), ang))
    body = body.cut(n)

# ---------------------------------------------------------------- hanging hole
hang = (cq.Workplane("XY").circle(5.0).extrude(30.0)
        .rotate((0, 0, 0), (1, 0, 0), -90)
        .translate((0.0, 25.0, 30.0)))
body = body.cut(hang)

result = body.clean()