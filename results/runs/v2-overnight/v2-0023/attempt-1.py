import cadquery as cq

# Kitchen oil-decanting funnel, all dimensions in mm.
# Wide cone (100 mm mouth) funnels into a narrow tapered spout (14 mm bore)
# that fits narrow oil bottles. A semicircular drip groove is cut into the
# underside of the spout near the tip so oil breaks off cleanly instead of
# running down the outside (no spilling down the side).

# Profile in the XZ plane: (radius, z), z=0 at the spout tip.
profile = [
    (7.0, 0.0),    # inner radius at tip
    (7.5, 45.0),   # inner radius where spout meets cone
    (50.0, 100.0), # inner radius at rim (100 mm mouth)
    (52.0, 100.0), # outer radius at rim (2 mm wall)
    (9.0, 45.0),   # outer radius at cone/spout junction
    (8.0, 0.0),    # outer radius at tip (spout tapers slightly)
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# Anti-drip groove: revolve a small circle on the underside of the spout,
# near the tip, so droplets collect in the channel and fall off.
groove = (
    cq.Workplane("XZ")
    .moveTo(7.8, 0.0)
    .circle(1.1)
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

result = body.cut(groove)