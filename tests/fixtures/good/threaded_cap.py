import cadquery as cq

# The mate for ``threaded_bottle.py``: a 38 mm cap, 16 mm tall with a 14 mm bore, whose internal
# thread is a helical rib fused to the bore wall. The skirt stops above the bottle's conical
# shoulder, which is what makes the pair a real assembly rather than a cap sitting in the cone. Internal crest 15.4 mm against the neck's 15.0 mm core, rib reaching 17.2 mm
# through a 16.8 mm bore, so the pair engages with 0.4 mm radial clearance and 0.6 mm of the rib is
# buried in the wall rather than left as a ledge that would read as a thin wall.
PITCH = 4.0
THREAD_HEIGHT = 12.0
THREAD_START = 1.0
CREST = 15.4
REACH = 17.2
BORE = 16.8
WIDTH = 1.4
TAPER = 0.2

helix = cq.Wire.makeHelix(pitch=PITCH, height=THREAD_HEIGHT, radius=CREST).translate(
    cq.Vector(0, 0, THREAD_START)
)
rib_profile = (
    cq.Workplane("XZ")
    .moveTo(CREST, THREAD_START)
    .lineTo(REACH, THREAD_START + TAPER)
    .lineTo(REACH, THREAD_START + TAPER + WIDTH)
    .lineTo(CREST, THREAD_START + 2 * TAPER + WIDTH)
    .close()
)
rib = rib_profile.sweep(cq.Workplane("XY").add(helix), makeSolid=True)

shell = (
    cq.Workplane("XY")
    .circle(19.0)
    .extrude(16.0)
    .faces(">Z")
    .workplane()
    .circle(BORE)
    .cutBlind(-14.0)
)

result = shell.union(rib)
