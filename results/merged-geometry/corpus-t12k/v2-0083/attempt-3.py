import cadquery as cq

# ---------------------------------------------------------------
# Couch-cushion remote dock
#  * open tray (pocket) that sits on the cushion tops
#  * tapered blade underneath that drops into the cushion gap
# ---------------------------------------------------------------

L_TRAY = 220.0
W_TRAY = 80.0
H_TRAY = 18.0
WALL   = 4.0
FLOOR  = 5.0

tray = (
    cq.Workplane("XY")
    .box(W_TRAY, L_TRAY, H_TRAY, centered=(True, True, False))
    .edges("|Z")
    .fillet(WALL)
)

pocket = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .box(W_TRAY - 2 * WALL, L_TRAY - 2 * WALL, H_TRAY, centered=(True, True, False))
)
tray = tray.cut(pocket)

notch = (
    cq.Workplane("XY")
    .box(14.0, 20.0, 12.0, centered=(True, True, False))
    .translate((0.0, L_TRAY / 2.0, 8.0))
)
tray = tray.cut(notch)

blade = (
    cq.Workplane("XY")
    .box(8.0, 150.0, 110.0, centered=(True, True, False))
    .translate((0.0, 0.0, -110.0))
)

result = tray.union(blade)