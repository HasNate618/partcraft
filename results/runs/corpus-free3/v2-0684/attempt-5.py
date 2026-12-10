import cadquery as cq
from cadquery import Selector

# ---------------------------------------------------------------- parameters (mm)
floor_t, rim_h = 4.5, 36.0      # floor thickness, finished rim height
r_out_b, r_out_t = 46.0, 44.0   # outer radius at base / at rim (slight draft)
r_in     = 41.0                 # inner wall radius
r_core   = 22.0                 # centre post radius (44 mm core)
post_h   = 34.0                 # post height
r_bore   = 14.0                 # through bore
notch_w, notch_d = 8.0, 11.0    # cord cradle slots in the rim

# ---------------------------------------------------------------- body of revolution
pts = [(r_bore, 0.0), (r_out_b, 0.0), (r_out_t, rim_h), (r_in, rim_h),
       (r_in, floor_t), (r_core, floor_t), (r_core, post_h), (r_bore, post_h)]

body = (cq.Workplane("XY")
        .polyline(pts).close()
        .revolve(360, (0, 0, 0), (0, 1, 0))
        .rotate((0, 0, 0), (1, 0, 0), 90))


def axis_circle(r, z, tol=0.4):
    """Selector: full circle of radius r lying in plane z, centred on the Z axis."""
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


# ---------------------------------------------------------------- soften corners
fails = []
for r, z, rad in [(r_out_b, 0.0, 2.0),
                  (r_in, floor_t, 3.0),
                  (r_core, floor_t, 3.0),
                  (r_core, post_h, 1.5),
                  (r_bore, post_h, 1.5),
                  (r_bore, 0.0, 0.8),
                  (r_in, rim_h, 1.0),
                  (r_out_t, rim_h, 1.0)]:
    try:
        body = body.edges(axis_circle(r, z)).fillet(rad)
    except Exception as ex:
        fails.append((r, z, rad, str(ex)[:80]))

# ---------------------------------------------------------------- cord cradles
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

body = body.clean()
if fails:
    raise RuntimeError("FILLET_FAILS " + repr(fails))
result = body