import cadquery as cq

H       = 58.0          # overall height
R_BOT   = 28.0          # outer radius at the base
R_TOP   = 33.0          # outer radius at the rim
WALL    = 2.4           # wall thickness
FLOOR   = 4.0           # floor thickness
SLOPE   = (R_TOP - R_BOT) / H

def r_out(z):
    return R_BOT + SLOPE * z

def r_in(z):
    return r_out(z) - WALL

# ---------------- outer shell ----------------
body = (
    cq.Workplane("XY")
    .circle(R_BOT)
    .workplane(offset=H)
    .circle(R_TOP)
    .loft()
)
body = body.faces("<Z").edges().fillet(3.0)

# ---------------- inner cavity ----------------
cav = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .circle(r_in(FLOOR))
    .workplane(offset=H + 2.0 - FLOOR)
    .circle(r_in(H) + SLOPE * 2.0)
    .loft()
)

cup = body.cut(cav)

# soften both rim edges
cup = cup.faces(">Z").edges().chamfer(0.8)

# ---------------- dividing ribs ----------------
cav_rib = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR - 2.0)
    .circle(r_in(FLOOR - 2.0) + 0.4)
    .workplane(offset=H + 2.0 - (FLOOR - 2.0))
    .circle(r_in(H) + SLOPE * 2.0 + 0.4)
    .loft()
)

RIB_T = 2.0
RIB_H = 30.0

ribs = None
for ang in (0.0, 45.0, 90.0, 135.0):
    b = (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 2.0)
        .rect(2 * R_TOP + 12.0, RIB_T)
        .extrude(RIB_H + 2.0)
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    ribs = b if ribs is None else ribs.union(b)

ribs = ribs.intersect(cav_rib)
cup = cup.union(ribs)

result = cup