import cadquery as cq

# ---------------- dimensions (mm) ----------------
W, D, T = 220.0, 55.0, 9.0          # rail width, depth(height in use), thickness
CORNER_R = 10.0
PEG_X = (-70.0, 0.0, 70.0)
TILT = 30.0                          # hook axis tilt: 30 deg from plate normal (print-safe)
BURY = 3.0                           # how deep the peg root sits inside the plate

# ---------------- back plate ----------------
plate = cq.Workplane("XY").box(W, D, T, centered=(True, True, False))
plate = plate.edges("|Z").fillet(CORNER_R)

# mounting holes: countersunk, cut before pegs are added
plate = (
    plate.faces(">Z").workplane()
    .pushPoints([(-92.0, 0.0), (92.0, 0.0)])
    .cskHole(4.5, 9.0, 90)
)

# ---------------- one hook (revolved profile, axis = +Z) ----------------
prof = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(11.0, 0.0)          # wide root boss, buried in the plate
    .lineTo(11.0, 2.5)
    .lineTo(5.2, 14.0)          # tapering root
    .lineTo(4.4, 34.0)          # shaft
    .lineTo(6.0, 43.0)          # gentle retaining flare
    .spline([(5.6, 44.6), (4.2, 45.8), (2.2, 46.4), (0.0, 46.6)],
            includeCurrent=True)   # rounded tip
    .lineTo(0.0, 0.0)
    .close()
    .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)

hooks = None
for x in PEG_X:
    h = prof.rotate((0, 0, 0), (1, 0, 0), -TILT).translate((x, 0.0, T - BURY))
    hooks = h if hooks is None else hooks.union(h)

result = plate.union(hooks).clean()