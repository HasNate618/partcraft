import cadquery as cq
import math

# ---------------- parameters ----------------
PLATE_W = 50.0      # backplate width  (X)
PLATE_H = 80.0      # backplate height (Z)
PLATE_T = 8.0       # backplate thick  (Y)
ARM_W   = 18.0      # hook arm width   (X)
ARM_T   = 6.0       # hook arm thickness (in the YZ plane)
HOLE_D  = 5.0       # clearance hole
CSK_D   = 10.0      # countersink major dia
CSK_A   = 90.0      # countersink included angle
HOLE_SP = 40.0      # vertical spacing of the two holes

HALF = ARM_T / 2.0

# ---------------- hook arm centreline (Y, Z) ----------------
# starts inside the plate, sweeps forward + gently up, then curls up 20 mm
ctrl = [(3.0, 34.0), (10.0, 34.3), (22.0, 36.2), (36.0, 40.5),
        (50.0, 47.5), (60.0, 56.5), (65.0, 70.0)]


def cr_samples(pts, n=40):
    """uniform Catmull-Rom -> dense polyline"""
    N = len(pts)
    out = []
    for i in range(N - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, N - 1)]
        m1 = ((p2[0] - p0[0]) * 0.5, (p2[1] - p0[1]) * 0.5)
        m2 = ((p3[0] - p1[0]) * 0.5, (p3[1] - p1[1]) * 0.5)
        for k in range(n):
            t = k / float(n)
            t2 = t * t
            t3 = t2 * t
            h00 = 2 * t3 - 3 * t2 + 1
            h10 = t3 - 2 * t2 + t
            h01 = -2 * t3 + 3 * t2
            h11 = t3 - t2
            out.append((h00 * p1[0] + h10 * m1[0] + h01 * p2[0] + h11 * m2[0],
                        h00 * p1[1] + h10 * m1[1] + h01 * p2[1] + h11 * m2[1]))
    out.append(pts[-1])
    return out


curve = cr_samples(ctrl, 40)

# tangents / normals along the centreline
tangents = []
for i in range(len(curve)):
    if i == 0:
        d = (curve[1][0] - curve[0][0], curve[1][1] - curve[0][1])
    elif i == len(curve) - 1:
        d = (curve[-1][0] - curve[-2][0], curve[-1][1] - curve[-2][1])
    else:
        d = (curve[i + 1][0] - curve[i - 1][0], curve[i + 1][1] - curve[i - 1][1])
    L = math.hypot(d[0], d[1])
    tangents.append((d[0] / L, d[1] / L))
normals = [(-t[1], t[0]) for t in tangents]

# offset both sides by half the arm thickness
outer = [(c[0] + HALF * n[0], c[1] + HALF * n[1]) for c, n in zip(curve, normals)]
inner = [(c[0] - HALF * n[0], c[1] - HALF * n[1]) for c, n in zip(curve, normals)]

# round off the free end with a semicircular cap
end = curve[-1]
te = tangents[-1]
ne = normals[-1]
cap = []
NCAP = 18
for k in range(1, NCAP):
    a = math.pi * k / NCAP
    dy = ne[0] * math.cos(a) + te[0] * math.sin(a)
    dz = ne[1] * math.cos(a) + te[1] * math.sin(a)
    cap.append((end[0] + HALF * dy, end[1] + HALF * dz))

profile = outer + cap + inner[::-1]

# ---------------- solid geometry ----------------
arm = (cq.Workplane("YZ")
       .polyline(profile)
       .close()
       .extrude(ARM_W / 2.0, both=True))

plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H, centered=(True, False, False))
         .edges("|Y").fillet(6.0))

# mounting holes with countersunk heads, drilled from the front face
cs_depth = (CSK_D / 2.0 - HOLE_D / 2.0) / math.tan(math.radians(CSK_A / 2.0))
cutters = []
for zc in (PLATE_H / 2.0 - HOLE_SP / 2.0, PLATE_H / 2.0 + HOLE_SP / 2.0):
    cyl = cq.Solid.makeCylinder(HOLE_D / 2.0, PLATE_T + 4.0,
                                cq.Vector(0, PLATE_T + 2.0, zc), cq.Vector(0, -1, 0))
    cone = cq.Solid.makeCone(CSK_D / 2.0, HOLE_D / 2.0, cs_depth,
                             cq.Vector(0, PLATE_T, zc), cq.Vector(0, -1, 0))
    cutters.append(cyl.fuse(cone))

plate_solid = plate.val()
for c in cutters:
    plate_solid = plate_solid.cut(c)

result = plate_solid.fuse(arm.val()).clean()

# blend the arm into the backplate with a fillet at the junction
root = cq.Workplane(obj=result).edges(
    cq.selectors.BoxSelector((-ARM_W, PLATE_T - 1.0, 24.0),
                            (ARM_W, PLATE_T + 1.0, 46.0))).fillet(4.0)
result = root.val().clean()

typ = "Solid" if result.Solids() else "?"
bb = result.BoundingBox()
print(typ, len(result.Solids()))
print("bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))