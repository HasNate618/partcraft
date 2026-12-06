import cadquery as cq

# A closed vessel with a 2 mm wall and a 2.5 mm floor, revolved from a profile.
# This is the fixture the hollowness probes are calibrated against: a section through it has two
# loops and a 2 mm gap, where the same profile filled solid would have one loop and no gap.
result = (
    cq.Workplane("XZ")
    .moveTo(0.0, 0.0)
    .lineTo(36.0, 0.0)
    .lineTo(36.0, 200.0)
    .lineTo(34.0, 200.0)
    .lineTo(34.0, 2.5)
    .lineTo(0.0, 2.5)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)
