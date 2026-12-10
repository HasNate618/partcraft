import cadquery as cq
import math

# ------------------------------------------------------------------
#  Bin-bag holder: a flared, bottomless "cone" that stands on the
#  floor.  The bag drops in through the top, its bottom passes out of
#  the open base and rests on the ground, and the top edge of the bag
#  is tucked into a V-shaped grip groove running all the way around
#  the rim.  The V narrows downwards (wedge grip) so the bag is held
#  firmly yet pulls straight out.
#
#  Printed upright (as used) the part needs no supports: every wall
#  leans outward going up (max 15 deg from vertical).
# ------------------------------------------------------------------

# ---------------- parameters (mm) ----------------
Z_TOP      = 220.0    # height of the rim's top face
R_BASE_OUT = 92.5     # outer radius at the floor
T_WALL     = 4.0      # cone wall thickness
FLARE_DEG  = 5.0      # outward flare of the cone wall
GAP_TOP    = 4.5      # width of the bag-grip V at the rim's top
T_OUTER    = 4.0      # thickness of the rim's outer lip
LIP_DEG    = 15.0     # lean of the rim's outer lip -> forms the V

tf = math.tan(math.radians(FLARE_DEG))
tl = math.tan(math.radians(LIP_DEG))
R_BASE_IN = R_BASE_OUT - T_WALL

o = lambda z: R_BASE_OUT + tf * z            # outer face of the cone
i = lambda z: R_BASE_IN  + tf * z            # inner face (bag side)
j = lambda z: o(Z_TOP) + GAP_TOP - (Z_TOP - z) * tl   # lip inner face
k = lambda z: j(z) + T_OUTER                 # lip outer face

# z where the lip's inner face meets the cone -> bottom of the V groove
z_apex = (R_BASE_OUT - o(Z_TOP) - GAP_TOP + Z_TOP * tl) / (tl - tf)
# z where the lip's outer face meets the cone -> bottom of the outer lip
z_lip  = (R_BASE_OUT - j(0.0) - T_OUTER) / (tl - tf)

profile = [
    (i(0.0),   0.0),        # bottom inner corner
    (o(0.0),   0.0),        # bottom outer corner
    (o(z_lip), z_lip),      # outer surface: flare of the rim starts
    (k(Z_TOP), Z_TOP),      # top outer corner
    (j(Z_TOP), Z_TOP),      # top of the grip groove (outer side)
    (o(z_apex), z_apex),    # bottom of the grip groove
    (o(Z_TOP), Z_TOP),      # top of the grip groove (inner side)
    (i(Z_TOP), Z_TOP),      # top inner corner
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    .clean()
)