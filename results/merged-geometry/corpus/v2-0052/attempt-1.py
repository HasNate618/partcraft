import cadquery as cq
from functools import reduce

W = 18.0  # overall width (Y)

def prism(pts):
    """Closed XZ polygon (list of (x,z)) extruded across the full width."""
    wp = cq.Workplane("XZ").moveTo(pts[0][0], pts[0][1])
    for p in pts[1:]:
        wp = wp.lineTo(p[0], p[1])
    return wp.close().extrude(W / 2.0, both=True)

def rect(x0, x1, z0, z1):
    return prism([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])

# ---------------- flat (printable) layout ----------------
# hinge centre at x = 0, jaw A to +X, jaw B to -X
# folded: 90 mm long (bend outer r=4 + jaw 86), 18 wide, 10 thick
solids = []

# jaw plates (3 mm thick)
solids.append(rect(5.0, 91.0, 0.0, 3.0))      # jaw A (carries the catch)
solids.append(rect(-87.0, -5.0, 0.0, 3.0))    # jaw B (carries the tip)

# living hinge web: 2 mm wall, flush with the inner faces
solids.append(rect(-5.2, 5.2, 1.0, 3.0))

# 3 mm gripping teeth: trapezoidal ridges, half-pitch offset so they interleave
for k in range(10):
    xc = 12.0 + 8.0 * k
    solids.append(prism([(xc - 1.8, 2.6), (xc + 1.8, 2.6),
                         (xc + 0.8, 6.0), (xc - 0.8, 6.0)]))
for k in range(10):
    xc = -(8.0 + 8.0 * k)
    solids.append(prism([(xc - 1.8, 2.6), (xc + 1.8, 2.6),
                         (xc + 0.8, 6.0), (xc - 0.8, 6.0)]))

# snap-lock tab: catch wall + overhanging barb at jaw A's tip
solids.append(rect(87.0, 91.0, 2.5, 10.0))
solids.append(prism([(84.5, 9.3), (88.0, 9.3), (88.0, 10.0), (85.5, 10.0)]))

body = reduce(lambda a, b: a.union(b), solids)

# hinge relief groove -> 0.8 mm flexible section (2 mm wall kept at the roots)
body = body.cut(prism([(-5.0, 0.9), (5.0, 0.9), (4.0, 2.2), (-4.0, 2.2)]))

# jaw B tip: tapered relief + lead-in chamfer so it snaps under the barb
body = body.cut(prism([(-87.5, -0.1), (-78.0, -0.1), (-78.0, 0.0), (-87.5, 0.5)]))
body = body.cut(prism([(-87.5, 0.4), (-85.5, 0.4), (-87.5, 1.7)]))

result = body.clean()