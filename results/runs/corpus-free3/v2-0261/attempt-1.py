import cadquery as cq

# ---------- parameters (mm) ----------
L, W, H = 300.0, 200.0, 25.0     # overall envelope
R_OUT   = 15.0                   # plan (vertical) corner fillet
WALL    = 2.0
FLOOR   = 2.0
RIM     = 10.0                   # flat rim width around the edge
LIP     = 1.5                    # rounded lip radius on rim edge
FLARE   = RIM - WALL             # 8 : rim overhang = basin inset
Z_FLARE = 15.0                   # start of the flare that carries the rim
NOTCH_W = 40.0                   # finger notch width (along Y, short sides)

# ---------- outer body ----------
# lower basin: 2 mm walls -> outer profile is 284 x 184 (inset 8 from the 300x200 envelope)
basin = (
    cq.Workplane("XY")
    .rect(L - 2 * FLARE, W - 2 * FLARE)
    .vertices().fillet(R_OUT - FLARE)
    .extrude(H)
)

# upper part: full 300 x 200 envelope, bottom edge chamfered 8 -> 45 deg flare, top edge = rounded lip
upper = (
    cq.Workplane("XY").workplane(offset=Z_FLARE)
    .rect(L, W)
    .vertices().fillet(R_OUT)
    .extrude(H - Z_FLARE)
)
upper = upper.faces("<Z").edges().chamfer(FLARE)
upper = upper.faces(">Z").edges().fillet(LIP)

body = basin.union(upper)

# ---------- well (cavity): 2 mm floor, walls 2 mm at the bottom, rim 10 mm wide on top ----------
cavity = (
    cq.Workplane("XY").workplane(offset=FLOOR)
    .rect(L - 2 * RIM, W - 2 * RIM)
    .vertices().fillet(R_OUT - RIM)
    .extrude(H - FLOOR + 1.0)
)
body = body.cut(cavity)

# soften the floor / wall junction (print + clean-out)
body = body.edges(
    cq.selectors.BoxSelector((-L, -W, FLOOR - 0.05), (L, W, FLOOR + 0.05))
).fillet(2.0)

# ---------- 40 mm finger notches on both short sides ----------
def notch():
    return (
        cq.Workplane("XY").workplane(offset=Z_FLARE)
        .center(L / 2 - FLARE + 5.0, 0)          # cutter spans X 142..152
        .rect(10.0, NOTCH_W)
        .vertices().fillet(4.0)
        .extrude(H)                              # up through the rim
    )

body = body.cut(notch())
body = body.cut(notch().mirror("YZ"))

result = body