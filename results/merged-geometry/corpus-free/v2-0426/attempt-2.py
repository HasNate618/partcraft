import cadquery as cq

# ---- main dimensions (mm) ----
L, W, T = 150.0, 100.0, 26.0      # base plate
FLOOR = 4.0                        # material left under each socket
MOUTH_CHAMFER = 2.0                # lead-in taper at each socket mouth

# ---- socket layout: (x, y, diameter) ----
sockets = [
    (-52.0,  27.0, 34.0),   # big chunky handles
    (  0.0,  27.0, 28.0),
    ( 52.0,  27.0, 22.0),
    (-48.0,  -8.0, 24.0),
    ( -6.0,  -8.0, 20.0),
    ( 32.0,  -8.0, 16.0),
    ( 60.0,  -8.0, 10.0),   # precision driver
]

# ---- base block ----
base = cq.Workplane("XY").box(L, W, T, centered=(True, True, False))

# soften the form: rounded corners, top edge chamfer, small bottom chamfer (elephant-foot)
base = base.edges("|Z").fillet(10.0)
base = base.faces(">Z").edges().chamfer(1.5)
base = base.faces("<Z").edges().chamfer(0.8)

# ---- sockets (blind, from the top) ----
cutters = []
for x, y, d in sockets:
    r = d / 2.0
    # straight bore, bottom at z = FLOOR
    cutters.append(
        cq.Solid.makeCylinder(
            r, (T - FLOOR) + 1.0, cq.Vector(x, y, FLOOR), cq.Vector(0, 0, 1)
        )
    )
    # funnel at the mouth so handles drop in easily
    cutters.append(
        cq.Solid.makeCone(
            r, r + MOUTH_CHAMFER, 3.0, cq.Vector(x, y, T - 2.0), cq.Vector(0, 0, 1)
        )
    )

# ---- shallow tray along the front for loose bits ----
tray = (
    cq.Workplane("XY")
    .box(130.0, 15.0, 20.0, centered=(True, True, False))
    .translate((0.0, -37.5, T - 8.0))
    .edges("|Z")
    .fillet(5.0)
)

# tiny vents through the socket floors: no trapped air, dust falls through
for x, y, d in sockets:
    cutters.append(
        cq.Solid.makeCylinder(1.0, FLOOR + 2.0, cq.Vector(x, y, -1.0), cq.Vector(0, 0, 1))
    )

for c in cutters:
    base = base.cut(c)
base = base.cut(tray)

result = base.clean()