import cadquery as cq

# ------------------------------------------------------------------
# Windowsill plant-pot stabiliser
#   - wide, heavy, low base  (140 mm dia) so the pot cannot tip
#   - stepped socket that centres and cradles common pot base sizes
#   - closed socket floor acts as a built-in water saucer
# ------------------------------------------------------------------
R_BOT    = 70.0   # outer radius at the base   -> 140 mm footprint
R_TOP    = 58.0   # outer radius at the top rim
H        = 24.0   # overall height
R_IN_TOP = 54.0   # socket radius at the top
FLOOR_Z  = 6.0    # height of the socket floor (solid weighted bottom)
R_FLOOR  = 36.0   # radius of the socket floor
CHAM     = 2.0    # chamfer under the base edge (clean first layer)

# closed revolve profile in the XZ plane: (radius, height)
profile = [
    (0.0,            0.0),        # centre of the bottom
    (R_BOT - CHAM,   0.0),        # bottom face
    (R_BOT,          CHAM),       # 45 deg chamfer on the base edge
    (R_BOT,          4.0),        # short vertical band
    (R_TOP,          H),          # flared outer cone
    (R_IN_TOP,       H),          # flat top rim (4 mm wide)
    (54.0,           19.0),       # seat A wall  -> pots 96-108 mm base
    (48.0,           19.0),       # ledge
    (48.0,           14.0),       # seat B wall  -> pots 84-96 mm base
    (42.0,           14.0),       # ledge
    (42.0,            9.0),       # seat C wall  -> pots 72-84 mm base
    (36.0,            9.0),       # ledge
    (36.0,        FLOOR_Z),       # drop to the socket floor
    (0.0,         FLOOR_Z),       # floor to the axis (small pots sit here)
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
    .clean()
)

# soften the top rim: no sharp lip against the pot, no chipped edge
result = result.faces(">Z").edges().fillet(1.2)

# shallow round groove in the underside - drop in a rubber O-ring or an
# elastic band for extra grip on a smooth / painted windowsill
oring_groove = (
    cq.Workplane("XZ")
    .moveTo(61.0, 0.5)
    .circle(1.5)
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)
result = result.cut(oring_groove)