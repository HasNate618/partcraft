import cadquery as cq

PAD_W = 60.0     # footprint of one corner grip
PAD_T = 4.0      # plate thickness (how far the board is raised)
RIM_W = 4.5      # width of the retaining rim
RIM_H = 6.0      # rim height above the board seat
H = PAD_T + RIM_H

# --- flat seat plate -------------------------------------------------
base = cq.Workplane("XY").box(PAD_W, PAD_W, PAD_T, centered=(False, False, False))

# --- L shaped retaining rim on the two outer edges ------------------
rim = (
    cq.Workplane("XY")
    .moveTo(0, 0)
    .lineTo(PAD_W, 0)
    .lineTo(PAD_W, RIM_W)
    .lineTo(RIM_W, RIM_W)
    .lineTo(RIM_W, PAD_W)
    .lineTo(0, PAD_W)
    .close()
    .extrude(H)
)

body = base.union(rim)

# round the outer corner (convex, vertical)
body = body.edges(cq.selectors.BoxSelector((-1, -1, -1), (1, 1, H + 1))).fillet(10.0)

# round the inner corner of the L where the board corner seats (concave, vertical)
body = body.edges(
    cq.selectors.BoxSelector((RIM_W - 0.6, RIM_W - 0.6, PAD_T - 0.6),
                             (RIM_W + 0.6, RIM_W + 0.6, H + 1))
).fillet(3.0)

# soften the whole rim top edge (rounded lead-in for the board corner)
body = body.faces(">Z").edges().fillet(1.5)

# --- non-slip concentric grip rings on the underside -----------------
rings = None
for i in range(8):
    r_in = 5.6 + i * 2.6
    r_out = r_in + 1.3
    ring = (
        cq.Workplane("XY")
        .workplane(offset=-0.45)
        .center(PAD_W / 2.0, PAD_W / 2.0)
        .circle(r_out)
        .circle(r_in)
        .extrude(1.05)
    )
    rings = ring if rings is None else rings.union(ring)

result = body.union(rings)