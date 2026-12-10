import cadquery as cq

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .rect(110, 75)
    .extrude(8)
    .edges("|Z").fillet(12)
    .faces(">Z").edges().fillet(3)
)

# shallow ring / cufflink dish in the front of the base
dish = (
    cq.Workplane("XY")
    .workplane(offset=5)
    .center(0, -24)
    .rect(38, 16)
    .extrude(4)
    .edges("|Z").fillet(6)
)
base = base.cut(dish)

# ---------------- stem ----------------
stem = (
    cq.Workplane("XY")
    .workplane(offset=6)
    .rect(46, 30)
    .extrude(46)              # z = 6 .. 52, buried inside the cushion
    .edges("|Z").fillet(10)
    .translate((0, 2, 0))
)

# ---------------- cushion (watch pillow) ----------------
pad = (
    cq.Workplane("XY")
    .box(56, 42, 38)
    .edges().fillet(14)
    .rotate((0, 0, 0), (1, 0, 0), -20)   # tilt top backwards -> face angled up
    .translate((0, 2, 50))
)

# ---------------- combine ----------------
result = base.union(stem).union(pad)
result = result.clean()

# soften the skirt where the stem springs from the base
try:
    trial = result.edges(
        cq.selectors.BoxSelector((-26, -17, 7.0), (26, 22, 9.0))
    ).fillet(3)
    if trial.val().isValid():
        result = trial
except Exception:
    pass