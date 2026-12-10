import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
H         = 95.0    # overall height: spout tip (z=0) -> mouth (z=H)
r_spout_i = 15.0    # spout bore radius (ID 30 - beans run straight through)
z_spout   = 24.0    # height of the straight cylindrical spout
wall      = 2.5     # wall thickness, measured perpendicular to the cone
r_mouth_i = 47.0    # bore radius at the mouth (ID 94)
r_rim_o   = 51.5    # outer radius of the rolled rim (OD 103, 4.5 mm lip)
z_rim     = 88.0    # height where the rim flare starts
cham      = 1.2     # chamfer on the spout tip (helps it drop into the hopper)

# uniform-wall geometry: bore is a straight cone, outer wall is a parallel offset
slope = (r_mouth_i - r_spout_i) / (H - z_spout)     # dr/dz
off   = wall / math.cos(math.atan(slope))           # horizontal wall offset
r_out_spout = r_spout_i + off                       # outer radius of spout (= cone bottom)
r_out_zrim  = r_out_spout + slope * (z_rim - z_spout)

# closed cross-section revolved about Z  (x = radius, y = height)
profile = [
    (r_out_spout - cham, 0.0),   # spout tip face
    (r_out_spout, cham),         # tip chamfer
    (r_out_spout, z_spout),      # outer spout wall
    (r_out_zrim, z_rim),         # outer cone (~24 deg from vertical: self-supporting)
    (r_rim_o, H),                # rolled rim flare (~35 deg)
    (r_mouth_i, H),              # rim top face
    (r_spout_i, z_spout),        # bore: inner cone
    (r_spout_i, 0.0),            # inner spout wall
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
    .clean()
)