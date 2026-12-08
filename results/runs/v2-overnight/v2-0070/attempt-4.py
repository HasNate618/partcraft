import cadquery as cq
import math

# ---------------- parameters (all mm) ----------------
P        = 1.5                          # pitch of M30x1.5
H_tri    = 0.866025 * P                 # fundamental triangle height
D_minor  = 30.0 - 1.25 * H_tri          # internal-thread minor dia ~ 28.376
r_minor  = D_minor / 2.0
r_major  = 15.0                         # internal thread major radius (M30)

thread_depth = 14.0                     # usable internal thread depth
top_thick    = 3.0                      # skirt/top wall thickness = 3 mm
body_h       = thread_depth + top_thick # 17 mm cylindrical body
dome_h       = 4.0                      # domed top rise
total_h      = body_h + dome_h          # 21 mm overall

af       = 45.0                         # across-flats size of 12 flats
r_in     = af / 2.0                     # 22.5 inscribed radius
r_corner = r_in / math.cos(math.radians(15))   # 23.305 corner radius
cham     = 0.8                          # entry-lip chamfer

# ---------------- dodecagonal body ----------------
body = cq.Workplane("XY").polygon(12, 2 * r_corner).extrude(body_h)

# ---------------- domed top (spherical cap, rise 4 mm) ----------------
# base radius kept 1 mm inside the flats so the dome meets the top face
# at a real angle instead of a tangent knife edge
r_dome = r_in - 1.0
R = (r_dome**2 + dome_h**2) / (2 * dome_h)        # sphere radius ~59.8
sphere = cq.Solid.makeSphere(R, cq.Vector(0, 0, total_h - R),
                             angleDegrees1=-90, angleDegrees2=90, angleDegrees3=360)
cap_cyl = cq.Solid.makeCylinder(r_dome, dome_h + 1.0, cq.Vector(0, 0, body_h))
dome = sphere.intersect(cap_cyl)
body = body.union(cq.Workplane(obj=dome))

# ---------------- internal bore at thread minor diameter ----------------
bore = cq.Solid.makeCylinder(r_minor, thread_depth + 1.0, cq.Vector(0, 0, -1.0))
body = body.cut(bore)

# ---------------- helical M30x1.5 thread groove (cut) ----------------
helix_h = thread_depth + 2 * P
helix = cq.Wire.makeHelix(P, helix_h, r_minor, center=cq.Vector(0, 0, -P))

r_base = r_minor - 0.25                 # base slightly inside the bore wall
r_apex = r_major + 0.05                 # apex just past major radius
w = 2 * (r_apex - r_base) * math.tan(math.radians(30))   # 60 deg flank
pts = [(r_base, -w / 2), (r_apex, 0.0), (r_base, w / 2)]
cutter = (cq.Workplane("XZ").polyline(pts).close()
          .sweep(helix, isFrenet=True))
body = body.cut(cutter)

# ---------------- 0.8 mm entry-lip chamfer (45 deg lead-in cone) ----------------
# cone is opened up so it fully clears the thread groove root at the lip
# (no feather edge) and its top edge lands inside the bore void
cone = cq.Solid.makeCone(15.45, r_minor - 0.2, 1.45, cq.Vector(0, 0, -0.2))
body = body.cut(cone)

result = body