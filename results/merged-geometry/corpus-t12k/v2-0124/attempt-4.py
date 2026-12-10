import cadquery as cq

# ---------------- parameters (mm) ----------------
H         = 48.0     # overall height
R_FOOT    = 85.0     # footprint radius (170 dia)
H_BAND    = 14.0     # height of the straight foot band
CH_BOT    = 3.0      # chamfer on the bottom outer edge
Z_FLOOR   = 4.0      # saucer floor height
R_POT0    = 45.0     # pot half-width at its base (fits a 120 dia pot)
POT_SLOPE = 0.136    # radial wall slope of the pot (~7.7 deg)
CLEAR     = 0.5      # radial clearance to the pot wall
H_FLARE   = 7.0      # lead-in flare height at the mouth
D_FLARE   = 4.5      # extra radius from the flare

PAD_R1, PAD_R2, PAD_D = 68.0, 72.5, 1.6     # anti-slip groove, underside
GR1,   GR2,   GR_D    = 62.0, 65.0, 1.2     # turned groove, top face

def r_bore(h):                        # bore radius, h mm above the socket floor
    return R_POT0 + POT_SLOPE * h + CLEAR

# ---------------- outer body: one revolved profile ----------------
p = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(PAD_R1, 0)
    .lineTo(PAD_R1, PAD_D)
    .lineTo(PAD_R2, PAD_D)
    .lineTo(PAD_R2, 0)
    .lineTo(R_FOOT - CH_BOT, 0)
    .lineTo(R_FOOT, CH_BOT)
    .lineTo(R_FOOT, H_BAND)
    .lineTo(74.0, 45.0)              # outer taper
    .lineTo(71.0, H)                 # top bevel
    .lineTo(GR2, H)
    .lineTo(GR2, H - GR_D)
    .lineTo(GR1, H - GR_D)
    .lineTo(GR1, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- conical pot socket (tool runs clear of the top face) ----------------
z_flare = H - H_FLARE
r_flare = r_bore(z_flare - Z_FLOOR)

socket = (
    cq.Workplane("XZ")
    .moveTo(0, Z_FLOOR)
    .lineTo(r_bore(0.0), Z_FLOOR)
    .lineTo(r_flare, z_flare)
    .lineTo(r_flare + D_FLARE, H + 5.0)
    .lineTo(0, H + 5.0)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

result = p.cut(socket, clean=False)