import cadquery as cq

# ---------------------------------------------------------------
# Shallow ring dish - single revolved profile (mm)
#   flat 52 dia base, flared wall out to a 70 dia rim,
#   shallow basin, tapered centre post for rings to slide over
# ---------------------------------------------------------------
BASE_R = 26.0     # radius of the flat underside
RIM_R = 35.0      # outer radius at the rim
RIM_Z = 13.0      # height where the rim round begins
RIM_TOP = 14.25   # top of the rounded rim (overall height)
FLOOR_Z = 4.0     # interior floor height (4 mm thick floor)
POST_R = 4.0      # post radius at the floor
POST_DOME_Z = 10.0  # centre of the domed post tip

profile = (
    cq.Workplane("XZ")
    # flat underside, centre out to the base edge
    .moveTo(0.0, 0.0)
    .lineTo(BASE_R, 0.0)
    # outside wall, flaring out to the rim
    .spline([(31.5, 4.0), (34.3, 8.5), (RIM_R, RIM_Z)],
            tangents=[(0.8, 0.6), (0.0, 1.0)])
    # rounded rim: 2.5 mm wide half round, apex at RIM_TOP
    .threePointArc((33.75, RIM_TOP), (32.5, RIM_Z))
    # inside basin, curving down to the floor
    .spline([(30.0, 8.5), (24.0, 5.4), (12.0, FLOOR_Z)],
            tangents=[(0.0, -1.0), (-1.0, 0.0)])
    # flat inner floor out to the post
    .lineTo(5.317, FLOOR_Z)
    # 1.5 mm fillet where the tapered post meets the floor
    .threePointArc((4.376, 4.332), (3.852, 5.180))
    # tapered post, r4.0 at the floor -> r2.8 at the dome
    .lineTo(2.8, POST_DOME_Z)
    # domed tip (2.8 mm radius hemisphere), tangent to the post
    .threePointArc((1.98, 11.98), (0.0, 12.8))
    .close()
)

result = profile.revolve(360)