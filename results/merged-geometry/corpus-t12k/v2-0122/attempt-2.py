import cadquery as cq

# ---------------------------------------------------------------
# Hose end holder / kink guard
# A flat blade stake driven into the soil with a deep saddle at the
# top; the nozzle end of the hose drops in and stays off the ground
# so it cannot kink or lie in the mud.
# Constant-thickness plate -> prints lying flat on its face:
# no supports, big flat bed contact, grain of the layers running
# along the load path.
# ---------------------------------------------------------------

T = 16.0        # plate thickness (Y)
R = 11.0        # saddle radius (fits a ~20 mm hose)
ZC = 116.0      # saddle arc centre height above ground
TOP = 138.0     # top of the cradle arms
OUT = 29.0      # outer face of cradle arms
INN = 11.0      # inner (groove) wall

prof = (
    cq.Workplane("XZ")
    .moveTo(-2.0, -70.0)                 # chisel tip (blunts the knife edge)
    .lineTo(-19.0, -24.0)
    .lineTo(-24.0, 0.0)                  # ground line: blade 48 mm wide
    .lineTo(-22.0, 34.0)                 # waist
    .lineTo(-19.0, 72.0)
    .lineTo(-24.0, 100.0)                # flare into the cradle
    .lineTo(-OUT, ZC)
    .lineTo(-OUT, TOP - 3.5)
    .lineTo(-OUT + 3.5, TOP)             # chamfered arm top
    .lineTo(-13.0, TOP)
    .lineTo(-INN, TOP - 2.0)             # groove lip chamfer
    .lineTo(-INN, ZC)                    # groove wall
    .threePointArc((0.0, ZC - R), (INN, ZC))   # saddle bottom
    .lineTo(INN, TOP - 2.0)
    .lineTo(13.0, TOP)
    .lineTo(OUT - 3.5, TOP)
    .lineTo(OUT, TOP - 3.5)
    .lineTo(OUT, ZC)
    .lineTo(24.0, 100.0)
    .lineTo(19.0, 72.0)
    .lineTo(22.0, 34.0)
    .lineTo(24.0, 0.0)
    .lineTo(19.0, -24.0)
    .lineTo(2.0, -70.0)
    .close()
)

result = prof.extrude(-T)