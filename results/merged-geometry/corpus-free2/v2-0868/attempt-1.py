import cadquery as cq

# ---------------- parameters (mm) ----------------
R_OUT        = 10.0   # outer radius -> 20 mm dia wheel
THK          = 6.0    # overall width (axial)
BORE_D       = 3.2    # clearance bore for an M3 axle / bolt
GROOVE_DEPTH = 1.2    # radial depth of the cord groove
GROOVE_BOT_W = 0.8    # width of the flat bottom of the V
CHAM_BORE    = 0.4    # chamfer on bore edges
CHAM_RIM     = 0.5    # chamfer on outer rim edges

R_GROOVE = R_OUT - GROOVE_DEPTH        # 8.8  groove bottom radius
G_BOT    = GROOVE_BOT_W / 2.0          # 0.4  half width at groove bottom
G_TOP    = G_BOT + GROOVE_DEPTH        # 1.6  half width at the rim (45 deg flanks)
RB       = BORE_D / 2.0                # 1.6
T        = THK / 2.0                   # 3.0

# ---------------- half cross-section, revolved about the Z axis ----------------
# local x = radius, local y = axial position
pts = [
    (RB + CHAM_BORE, -T),              # bore, bottom chamfer
    (R_OUT - CHAM_RIM, -T),            # bottom flat face
    (R_OUT, -T + CHAM_RIM),            # outer rim chamfer
    (R_OUT, -G_TOP),                   # lower flange lip
    (R_GROOVE, -G_BOT),                # 45 deg flank down into the groove
    (R_GROOVE, G_BOT),                 # flat groove bottom (cord seat)
    (R_OUT, G_TOP),                    # 45 deg flank up out of the groove
    (R_OUT, T - CHAM_RIM),             # upper flange lip
    (R_OUT - CHAM_RIM, T),             # outer rim chamfer
    (RB + CHAM_BORE, T),               # top flat face
    (RB, T - CHAM_BORE),               # bore, top chamfer
    (RB, -T + CHAM_BORE),              # bore wall
]

result = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
    .val()
)