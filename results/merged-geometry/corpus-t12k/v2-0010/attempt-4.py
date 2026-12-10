import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 130.0, 88.0, 22.0     # outer length, width, height
wall    = 3.5                    # wall / rim thickness
rc      = 14.0                   # outer corner radius
k       = 0.0615                 # interior floor slope (rise per mm in +X) ~3.5 deg
Z0      = 8.0                    # interior floor height at x = 0
ridge_h = 3.0                    # ridge height above the floor
ridge_w = 4.5                    # ridge width
ridge_ys = (-28.0, -14.0, 0.0, 14.0, 28.0)
rx0, rx1 = -56.0, 56.0           # ridge extent in X
spout_half_w = 31.0              # half width of the front spillway

# ---------------- open tray body ----------------
body = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(rc)
body = body.faces(">Z").shell(-wall)

# ---------------- helper: slab between two planes parallel to the floor ----------------
def slab(zb, zt, Lx=400.0, Wy=400.0):
    """Region Z0+zb+k*x <= z <= Z0+zt+k*x as a big solid block."""
    pts = [(-Lx, Z0 + zb - k * Lx), (Lx, Z0 + zb + k * Lx),
           (Lx, Z0 + zt + k * Lx), (-Lx, Z0 + zt - k * Lx)]
    return cq.Workplane("XZ", origin=(0, Wy / 2.0, 0)).polyline(pts).close().extrude(Wy)

# ---------------- rounded prism helper ----------------
def rprism(xl, yl, r, zb, zt):
    return (cq.Workplane("XY").rect(xl, yl).extrude(zt - zb)
            .edges("|Z").fillet(r).translate((0, 0, zb)))

# ---------------- wedge that makes the interior floor slope ----------------
wedge = rprism(L - 2 * wall + 2.0, W - 2 * wall + 2.0, rc - wall + 2.0, 0.0, 30.0)
wedge = wedge.intersect(slab(-5.0, 0.0))

# ---------------- drainage ridges running down the slope ----------------
ridges = (cq.Workplane("XY")
          .pushPoints([(0.0, y) for y in ridge_ys])
          .rect(rx1 - rx0, ridge_w)
          .extrude(30.0)
          .intersect(slab(-3.0, ridge_h)))

dish = body.union(wedge).union(ridges)

# ---------------- front spillway: low wall cut flush with the sloped floor ----------------
spout = (cq.Workplane("XY").center(-65.0, 0.0).rect(12.0, 2 * spout_half_w).extrude(60.0)
         .intersect(slab(0.0, 60.0)))
dish = dish.cut(spout)

# soften the sharp rim for comfort and durability
dish = dish.faces(">Z").edges().fillet(0.8)

result = dish