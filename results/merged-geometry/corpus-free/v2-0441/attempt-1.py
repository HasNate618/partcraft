import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 90.0          # overall width (X)
D        = 85.0          # overall depth (Y)
base_t   = 6.0           # base plate thickness
lip_y    = 75.0          # inner face of front lip
lip_h    = 20.0          # top of front lip
B        = 58.0          # back-rest front face where it meets base top
alpha    = math.radians(20.0)   # back-rest lean from vertical
top_z    = 100.0         # top of back rest
t        = 8.0           # back rest thickness (perpendicular)

tan_a, sin_a, cos_a = math.tan(alpha), math.sin(alpha), math.cos(alpha)

# front face of back rest
fy_top = B - (top_z - base_t) * tan_a

# back face of back rest (offset perpendicular by t)
by0 = B - t * cos_a
bz0 = base_t - t * sin_a
by_top  = by0 - ((top_z   - bz0) / cos_a) * sin_a
by_base = by0 - ((base_t  - bz0) / cos_a) * sin_a

profile = [
    (0.0, 0.0),
    (D, 0.0),
    (D, lip_h),
    (lip_y, lip_h),
    (lip_y, base_t),
    (B, base_t),
    (fy_top, top_z),
    (by_top, top_z),
    (by_base, base_t),
    (0.0, base_t),
]

blank = cq.Workplane("YZ").polyline(profile).close().extrude(W / 2.0, both=True)

def fil(wp, y, z, r, tol=1.2):
    box = cq.selectors.BoxSelector((-W, y - tol, z - tol), (W, y + tol, z + tol))
    return wp.edges(box).fillet(r)

part = blank
# front lip
part = fil(part, D, lip_h, 4.0)
part = fil(part, lip_y, lip_h, 4.0)
part = fil(part, lip_y, base_t, 3.0)
# back rest seat corners
part = fil(part, B, base_t, 3.0)
part = fil(part, by_base, base_t, 3.0)
# back rest top
part = fil(part, fy_top, top_z, 2.0)
part = fil(part, by_top, top_z, 2.0)
# base bottom / rear edges
part = fil(part, D, 0.0, 2.0)
part = fil(part, 0.0, 0.0, 2.0)
part = fil(part, 0.0, base_t, 2.0)

result = part