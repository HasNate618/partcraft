import cadquery as cq

# ---------------- dimensions (mm) ----------------
BODY_OD    = 30.0    # collar body outer diameter
BODY_LEN   = 10.0    # collar body length
FLANGE_OD  = 40.0    # flange outer diameter
FLANGE_T   = 4.0     # flange thickness
BORE_D     = 15.2    # bore, running clearance for a 15 mm shaft
HOLE_D     = 4.5     # flange mounting holes
HOLE_PITCH = 30.0    # centre-to-centre distance of the two holes

# ---------------- flange (z = 0 .. 4) with its two mounting holes ----------------
flange = cq.Workplane("XY").circle(FLANGE_OD / 2.0).extrude(FLANGE_T)
for x in (HOLE_PITCH / 2.0, -HOLE_PITCH / 2.0):
    drill = (
        cq.Workplane("XY", origin=(x, 0.0, -1.0))
        .circle(HOLE_D / 2.0)
        .extrude(FLANGE_T + 2.0)          # z = -1 .. 5 -> clears the 4 mm flange
    )
    flange = flange.cut(drill)

# ---------------- collar body (z = 4 .. 14) ----------------
body = (
    cq.Workplane("XY", origin=(0.0, 0.0, FLANGE_T))
    .circle(BODY_OD / 2.0)
    .extrude(BODY_LEN)
)

# ---------------- union, then bore right through ----------------
part = flange.union(body)
bore = (
    cq.Workplane("XY", origin=(0.0, 0.0, -1.0))
    .circle(BORE_D / 2.0)
    .extrude(FLANGE_T + BODY_LEN + 2.0)   # z = -1 .. 15, through everything
)
result = part.cut(bore)