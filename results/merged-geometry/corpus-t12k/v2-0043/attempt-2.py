import cadquery as cq

# ---------------- dimensions (mm) ----------------
W, H, T = 150.0, 60.0, 6.0        # back plate: width, height, thickness
CR = 10.0                          # plate corner radius
HOOK_X = (-51.0, -17.0, 17.0, 51.0)
R_BASE, R_MID, R_TIP = 8.0, 4.5, 4.0
PEG_L, BEND_R, TIP_L = 16.0, 4.5, 6.0
R_HOLE, R_CSK = 2.2, 4.6
SCREWS = [(x, y) for x in (-51.0, 51.0) for y in (-20.0, 20.0)]

# hook grows in +Z from the front face; +Y is "down" once installed on the wall
ZT = PEG_L - 1.0                   # bend path starts slightly inside the taper


def make_hook():
    peg = (
        cq.Workplane("XY")
        .circle(R_BASE)
        .workplane(offset=3.0).circle(R_MID)
        .workplane(offset=PEG_L - 3.0).circle(R_TIP)
        .loft(ruled=True)
    )

    mid = (-BEND_R + 0.70711 * BEND_R, ZT + 0.70711 * BEND_R)
    path = (
        cq.Workplane("YZ")
        .moveTo(0.0, ZT)
        .threePointArc(mid, (-BEND_R, ZT + BEND_R))
        .lineTo(-BEND_R - TIP_L, ZT + BEND_R)
    )
    bend = cq.Workplane("XY").workplane(offset=ZT).circle(R_TIP).sweep(path)

    tip = (
        cq.Workplane("XY")
        .workplane(offset=ZT + BEND_R)
        .center(0.0, -(BEND_R + TIP_L))
        .sphere(R_TIP)
    )
    return peg.union(bend).union(tip)


# ---------------- back plate ----------------
plate = (
    cq.Workplane("XY")
    .rect(W, H)
    .extrude(T)
    .edges("|Z")
    .fillet(CR)
)
plate = plate.faces(">Z").edges().fillet(1.5)

# ---------------- countersunk screw holes ----------------
tool = None
for (x, y) in SCREWS:
    thru = cq.Solid.makeCylinder(R_HOLE, T + 4.0, cq.Vector(x, y, -2.0))
    cs = cq.Solid.makeCone(R_CSK, R_HOLE, R_CSK - R_HOLE,
                           cq.Vector(x, y, T - (R_CSK - R_HOLE)))
    piece = thru.fuse(cs)
    tool = piece if tool is None else tool.fuse(piece)

solid = plate.val().cut(tool)

# ---------------- hooks ----------------
hook = make_hook()
for x in HOOK_X:
    solid = solid.fuse(hook.translate((x, 0.0, T)).val())

result = cq.Workplane("XY").add(solid).clean()