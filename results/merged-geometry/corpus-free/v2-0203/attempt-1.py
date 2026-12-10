import cadquery as cq

# ---------------- parameters (mm) ----------------
H         = 100.0   # overall height (spout tip z=0 -> mouth z=H)
r_mouth_o = 59.0    # outer radius of the rolled rim (OD 118)
r_mouth_i = 52.0    # bore radius at the mouth (ID 104)
r_cone_o  = 55.0    # outer radius of the main cone, just below the rim
z_rim     = 95.0    # height where the rim flare begins
r_spout_o = 18.0    # spout outer radius (OD 36)
r_spout_i = 15.0    # spout bore radius (ID 30)
z_spout   = 25.0    # height of the straight cylindrical spout
cham      = 1.5     # chamfer on the spout tip (helps it slide into the hopper)

# closed cross-section, revolved about Z; x = radius, y = height
profile = [
    (r_spout_o - cham, 0.0),   # spout tip face
    (r_spout_o, cham),         # tip chamfer
    (r_spout_o, z_spout),      # outer spout wall
    (r_cone_o, z_rim),         # outer cone (self-supporting ~27 deg from vertical)
    (r_mouth_o, H),            # flared rim
    (r_mouth_i, H),            # mouth top face
    (r_spout_i, z_spout),      # inner cone (bore)
    (r_spout_i, 0.0),          # inner spout wall
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

result = result.clean()