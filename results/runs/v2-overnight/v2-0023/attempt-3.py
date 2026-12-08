import cadquery as cq

# Kitchen oil-decanting funnel, all dimensions in mm.
# Wide cone (104 mm outer mouth) funnels into a narrow spout (14 mm bore)
# that fits narrow oil bottles. A semicircular drip groove is revolved into
# the underside of the spout near the tip so oil breaks off cleanly instead
# of running down the outside (no spilling down the side).

# Profile in the XZ plane: (radius, z), z=0 at the spout tip.
# Spout: 2 mm wall (bore r=7, outer r=9), 45 mm long.
# Cone flares to r=50 inner / r=52 outer over 55 mm height.
# Drip groove: 0.8 mm radius semicircular channel in the 2 mm wide tip face,
# centred at r=8.
profile = (
    cq.Workplane("XZ")
    .moveTo(7.0, 0.0)
    .lineTo(7.2, 0.0)
    .threePointArc((8.0, 0.8), (8.8, 0.0))  # drip groove on underside
    .lineTo(9.0, 0.0)
    .lineTo(9.0, 45.0)     # outer spout wall
    .lineTo(52.0, 100.0)   # outer cone wall
    .lineTo(50.0, 100.0)   # rim (2 mm thick)
    .lineTo(7.5, 45.0)     # inner cone wall
    .close()
)

# Revolve around the global Z axis (local Y of the XZ workplane).
result = profile.revolve(360, (0, 0, 0), (0, 1, 0))