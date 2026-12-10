import cadquery as cq

L, W, H = 180.0, 120.0, 40.0
wall, floor_t = 2.0, 2.0
r_in = 5.0
r_out = r_in + wall          # 7.0
bead_r = 0.75                # bead dia 1.5
rim_z = H - bead_r           # 39.25 : top of walls, bead crest at 40

# ---- outer shell body
body = (cq.Workplane("XY").rect(L, W).extrude(rim_z)
        .edges("|Z").fillet(r_out))

# ---- inner cavity
cavity = (cq.Workplane("XY").workplane(offset=floor_t)
          .rect(L - 2 * wall, W - 2 * wall).extrude(rim_z - floor_t)
          .edges("|Z").fillet(r_in))
body = body.cut(cavity)

# ---- rim bead: circular section tube (dia 1.5) on the wall centreline
# bead centreline: rounded rectangle, half-dims a x b, corner radius rc
a, b = L / 2 - bead_r, W / 2 - bead_r        # 89.25, 59.25
rc = r_out - bead_r                          # 6.25
cx, cy = a - rc, b - rc                      # 83, 53  (corner arc centres)
z = rim_z

runs = [
    cq.Solid.makeCylinder(bead_r, 2 * cx, cq.Vector(-cx, b, z), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(bead_r, 2 * cx, cq.Vector(-cx, -b, z), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(bead_r, 2 * cy, cq.Vector(a, -cy, z), cq.Vector(0, 1, 0)),
    cq.Solid.makeCylinder(bead_r, 2 * cy, cq.Vector(-a, -cy, z), cq.Vector(0, 1, 0)),
]
bends = [
    cq.Solid.makeTorus(rc, bead_r, cq.Vector(sx * cx, sy * cy, z), cq.Vector(0, 0, 1))
    for sx in (-1, 1) for sy in (-1, 1)
]
tube = runs[0].fuse(*runs[1:], *bends).clean()

# annular band that bounds the bead exactly
band = (cq.Workplane("XY").workplane(offset=z - bead_r)
        .rect(L, W).extrude(2 * bead_r).edges("|Z").fillet(r_out))
band = band.cut(cq.Workplane("XY").workplane(offset=z - bead_r)
                .rect(L - 2 * bead_r - 1.5, W - 2 * bead_r - 1.5)
                .extrude(2 * bead_r).edges("|Z").fillet(rc - bead_r))
bead = tube.intersect(band.val())

result = body.union(bead).clean()