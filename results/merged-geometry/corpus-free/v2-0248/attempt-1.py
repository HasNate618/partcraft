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

# ---- rim bead: square-section ring, then round its horizontal edges
ring_outer = (cq.Workplane("XY").workplane(offset=rim_z - bead_r)
              .rect(L, W).extrude(2 * bead_r).edges("|Z").fillet(r_out))
ring_inner = (cq.Workplane("XY").workplane(offset=rim_z - bead_r)
              .rect(L - 3.0, W - 3.0).extrude(2 * bead_r)
              .edges("|Z").fillet(r_out - 1.5))
ring = ring_outer.cut(ring_inner)
ring = ring.edges("not |Z").fillet(bead_r)

result = body.union(ring)