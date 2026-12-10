import cadquery as cq

# --- Crumb tray for under a toaster -----------------------------------------
L      = 240.0   # X: width  (fits a 2-slice toaster footprint + margin)
D      = 180.0   # Y: depth
H      = 15.0    # Z: total tray height
T      = 2.5     # wall / floor thickness
R      = 14.0    # outer corner radius
RIM    = 0.5     # rim softening chamfer
TAB_W  = 64.0    # front grab-tab width
TAB_R  = 6.0     # grab-tab corner radius
OVER   = 2.0     # tab overlap into the floor for a solid union

# Tray body: rounded-corner box, hollowed from the top so the walls and the
# floor come out at thickness T with an open top.
tray = (
    cq.Workplane("XY")
    .box(L, D, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(R)
    .faces(">Z")
    .shell(-T)
)

# Soften the whole top rim (outer + inner loops) so it is comfortable to wipe.
tray = tray.edges(
    cq.selectors.BoxSelector((-L/2 - 1, -D/2 - 1, H - 1.0),
                             ( L/2 + 1,  D/2 + 1, H + 1.0))
).chamfer(RIM)

# Front grab tab: a flat lug flush with the underside of the floor, sticking
# out of the -Y wall so the tray can be pulled out from under the toaster.
TAB_L = 20.0 + OVER
tab = (
    cq.Workplane("XY")
    .box(TAB_W, TAB_L, T, centered=(True, False, False))
    .translate((0, -D/2 - (TAB_L - OVER), 0))
)

# Round the two outer corners of the tab only.
tab = tab.edges(
    cq.selectors.BoxSelector((-TAB_W/2 - 1, -D/2 - (TAB_L - OVER) - 1, 0.3 * T),
                             ( TAB_W/2 + 1, -D/2 - (TAB_L - OVER) + 1, 0.7 * T))
).fillet(TAB_R)

result = tray.union(tab).clean()