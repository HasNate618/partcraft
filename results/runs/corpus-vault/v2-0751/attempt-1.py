import cadquery as cq

# Router cable organizer - 150 x 80 x 40 mm wall box, 2 mm walls
L, W, H = 150.0, 80.0, 40.0
T = 2.0
BASE = 4.0
RAIL_H = 4.0
LEDGE = 2.0
R_OUT, R_IN, R_RAIL = 6.0, 4.0, 2.0
SLOT_W, SLOT_D = 10.0, 10.0
HOLE_D = 3.0
E = 1.0

# outer shell with rounded vertical corners
part = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(False, False, False))
    .edges("|Z")
    .fillet(R_OUT)
)

# main cavity from base to underside of lid rail
cavity = (
    cq.Workplane("XY")
    .box(L - 2 * T, W - 2 * T, H - BASE - RAIL_H, centered=(False, False, False))
    .edges("|Z")
    .fillet(R_IN)
    .translate((T, T, BASE))
)
part = part.cut(cavity)

# lid-rail recess -> leaves a 2 mm ledge at Z = H - RAIL_H
recess = (
    cq.Workplane("XY")
    .box(L - 2 * (T + LEDGE), W - 2 * (T + LEDGE), RAIL_H + E, centered=(False, False, False))
    .edges("|Z")
    .fillet(R_RAIL)
    .translate((T + LEDGE, T + LEDGE, H - RAIL_H))
)
part = part.cut(recess)


def cutter(x, y, z, dx, dy, dz):
    return (
        cq.Workplane("XY")
        .box(dx, dy, dz, centered=(False, False, False))
        .translate((x, y, z))
    )


# four 10 mm cable exit slots in the lid rail: 2 front, 1 per end wall
for cx in (50.0, 100.0):
    part = part.cut(
        cutter(cx - SLOT_W / 2, W - T - E, H - SLOT_D, SLOT_W, T + 2 * E, SLOT_D + E)
    )
for wx in (0.0, L - T):
    part = part.cut(
        cutter(wx - E, W / 2 - SLOT_W / 2, H - SLOT_D, T + 2 * E, SLOT_W, SLOT_D + E)
    )

# two 3 mm wall-mount holes through the back wall (Y = 0..T)
for hx in (25.0, L - 25.0):
    part = part.cut(
        cq.Workplane("XY").add(
            cq.Solid.makeCylinder(
                HOLE_D / 2, T + 2 * E, cq.Vector(hx, -E, 20.0), cq.Vector(0, 1, 0)
            )
        )
    )

result = part