import cadquery as cq

# ---------------------------------------------------------------
# Hose end holder / kink guard
# Flat blade stake driven into the soil, with a deep saddle at the
# top that the nozzle end of the hose drops into, keeping it out of
# the mud.  Designed as a constant-thickness plate so it prints
# lying flat on its face: no supports, excellent bed adhesion.
# ---------------------------------------------------------------

T = 16.0      # plate thickness (Y)
R = 11.0      # groove radius
ZC = 178.0    # groove arc centre height above ground
ARM_TOP = 210.0

prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, -85.0)          # ground spike tip
    .lineTo(-20.0, -30.0)
    .lineTo(-26.0, 0.0)          # ground line, blade 52 mm wide
    .lineTo(-24.0, 45.0)         # waist
    .lineTo(-20.0, 110.0)
    .lineTo(-26.0, 150.0)        # flare into cradle
    .lineTo(-32.0, 175.0)
    .lineTo(-32.0, 206.0)        # left arm outer wall
    .lineTo(-28.0, 210.0)        # chamfered arm top
    .lineTo(-13.0, 210.0)
    .lineTo(-11.0, 208.0)        # groove lip chamfer
    .lineTo(-11.0, ZC)           # groove wall
    .threePointArc((0.0, ZC - R), (11.0, ZC))   # saddle bottom
    .lineTo(11.0, 208.0)
    .lineTo(13.0, 210.0)
    .lineTo(28.0, 210.0)
    .lineTo(32.0, 206.0)
    .lineTo(32.0, 175.0)
    .lineTo(26.0, 150.0)
    .lineTo(20.0, 110.0)
    .lineTo(24.0, 45.0)
    .lineTo(26.0, 0.0)
    .lineTo(20.0, -30.0)
    .close()
)

solid = prof.extrude(-T)

# tidy the vertical (Y-parallel) outer arm corners with a small round
try:
    solid = solid.edges(cq.selectors.BoxSelector((-34, -20, 203), (-30, 20, 212))).fillet(3.0)
    solid = solid.edges(cq.selectors.BoxSelector((30, -20, 203), (34, 20, 212))).fillet(3.0)
except Exception:
    pass

result = solid