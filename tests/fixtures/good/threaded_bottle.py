import cadquery as cq

# An 80 mm bottle with a hollow body and a coarse square-form thread on a 30 mm neck.
# The thread is a trapezoidal profile swept along a helix and fused to the neck core — the idiom a
# teacher must produce for any threaded part. Flanks are near-radial and the crest flat is 1.4 mm,
# so the crest does not register as a thin wall. ``threaded_cap.py`` is its mate.
PITCH = 4.0
THREAD_HEIGHT = 12.0
SHOULDER_TOP = 160.0
NECK_TOP = 162.0
CORE = 15.0
DEPTH = 1.6
WIDTH = 1.4
TAPER = 0.2

helix = cq.Wire.makeHelix(pitch=PITCH, height=THREAD_HEIGHT, radius=CORE).translate(
    cq.Vector(0, 0, NECK_TOP)
)
thread_profile = (
    cq.Workplane("XZ")
    .moveTo(CORE, NECK_TOP)
    .lineTo(CORE + DEPTH, NECK_TOP + TAPER)
    .lineTo(CORE + DEPTH, NECK_TOP + TAPER + WIDTH)
    .lineTo(CORE, NECK_TOP + 2 * TAPER + WIDTH)
    .close()
)
thread = thread_profile.sweep(cq.Workplane("XY").add(helix), makeSolid=True)

body = (
    cq.Workplane("XY")
    .circle(36.0)
    .extrude(140.0)
    .faces(">Z")
    .workplane()
    .circle(34.0)
    .cutBlind(-138.0)
)
# The shoulder is a 45 degree cone, not a flat plate: a flat cap spanning 68 mm is a long bridge and
# the slicer rightly refuses to call it print-ready.
shoulder = (
    cq.Workplane("XY")
    .workplane(offset=140.0)
    .circle(36.0)
    .workplane(offset=20.0)
    .circle(16.0)
    .loft()
)
neck_bore = cq.Workplane("XY").workplane(offset=140.0).circle(12.0).extrude(44.0)
neck = cq.Workplane("XY").workplane(offset=SHOULDER_TOP).circle(16.0).circle(12.0).extrude(20.0)
neck_core = cq.Workplane("XY").workplane(offset=SHOULDER_TOP).circle(CORE).extrude(20.0)

result = body.union(shoulder).cut(neck_bore).union(neck).union(neck_core).union(thread)
