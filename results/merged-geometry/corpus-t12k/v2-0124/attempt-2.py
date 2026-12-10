import cadquery as cq

# ---------------- parameters (mm) ----------------
H         = 48.0     # overall height
R_FOOT    = 85.0     # footprint radius (170 dia)
R_TOP     = 74.0     # outer radius at the top (148 dia)
H_BAND    = 14.0     # height of the straight foot band
CH_BOT    = 3.0      # chamfer on the bottom outer edge
Z_FLOOR   = 4.0      # saucer floor height
R_POT0    = 45.0     # pot half-width at its base (fits a 120 dia pot)
POT_SLOPE = 0.136    # radial wall slope of the pot (~7.7 deg)
CLEAR     = 0.5      # radial clearance to the pot wall
H_FLARE   = 7.0      # lead-in flare height at the mouth
D_FLARE   = 4.5      # extra radius from the flare

def r_bore(h):                        # bore radius, h mm above the socket floor
    return R_POT0 + POT_SLOPE * h + CLEAR

# ---------------- outer body (top edge rounded in the profile) ----------------
outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_FOOT - CH_BOT, 0)
    .lineTo(R_FOOT, CH_BOT)
    .lineTo(R_FOOT, H_BAND)
    .lineTo(74.896, 45.230)
    .threePointArc((73.440, 47.240), (71.090, 48.0))
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

# ---------------- conical pot socket ----------------
z_flare = H - H_FLARE
r_flare = r_bore(z_flare - Z_FLOOR)

socket = (
    cq.Workplane("XZ")
    .moveTo(0, Z_FLOOR)
    .lineTo(r_bore(0.0), Z_FLOOR)
    .lineTo(r_flare, z_flare)
    .lineTo(r_flare + D_FLARE, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 0, 1))
)

part = outer.cut(socket)

# ---------------- turned detail groove on the top face ----------------
groove_top = (
    cq.Workplane("XY")
    .workplane(offset=H - 1.2)
    .circle(65.0)
    .circle(62.0)
    .extrude(1.2)
)
part = part.cut(groove_top)

# ---------------- recess for a non-slip cord on the underside ----------------
groove_bot = (
    cq.Workplane("XY")
    .circle(72.5)
    .circle(68.0)
    .extrude(1.6)
)
part = part.cut(groove_bot)

part = part.clean()
result = part