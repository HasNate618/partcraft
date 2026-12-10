import cadquery as cq

# ---------------------------------------------------------------------------
# Monitor-top headphone hook
#   A compliant U-clamp straddles the top edge of the monitor; a forward and
#   upward swept arm in front of the bezel gives the headphone headband a
#   cradle to hang in.
#   Frame: +Z up, +Y towards the back of the monitor, X = width.
#   The monitor's top edge plane is Z = 0.
#   Built as a true 2D profile extruded along X (so it also prints perfectly
#   lying on its side).
# ---------------------------------------------------------------------------

W      = 34.0      # width along the monitor's top edge
GAP    = 15.0      # clear cavity for the panel edge
T_FR   = 3.5       # front plate thickness
T_BK   = 2.5       # rear (compliant) arm thickness
BRIDGE = 4.0       # top bridge thickness (Z = 0 .. 4)
Z_H    = -42.0     # bottom of the front plate
Z_BK   = -40.0     # bottom of the rear arm

yf  = -GAP / 2.0        # -7.5  front inner face
yb  =  GAP / 2.0        # +7.5  rear inner face
yfo = yf - T_FR         # -11.0 front outer face (also the hook cradle wall)
ybo = yb + T_BK         # +10.0 rear outer face

pts = [
    (yfo, BRIDGE),          # up the front outer face ...
    (ybo, BRIDGE),          # top bridge
    (ybo, Z_BK),            # rear outer face down
    (yb,  Z_BK),            # rear arm bottom
    (yb,  -36.0),            # rib (grip) lower flank
    (yb - 1.3, -33.0),      # rib crest
    (yb,  -30.0),            # rib upper flank
    (yb,  0.0),             # rear inner face up
    (yf,  0.0),             # bridge underside (panel seat)
    (yf,  Z_H),             # front inner face down
    (yfo, Z_H),             # front plate bottom
    (-35.0, -18.0),          # hook arm underside, 45 deg up and forward
    (-35.0, -14.5),          # arm end face
    (-35.0, -4.5),           # hook lip, outer face up
    (-31.5, -4.5),           # lip top
    (-31.5, -18.0),          # lip inner face down to the arm's top surface
    (-11.0, -38.5),          # arm top surface back to the cradle
]

hook = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# soften every silhouette edge that runs along X
try:
    result = hook.edges("|X").fillet(1.2)
except Exception:
    try:
        result = hook.edges("|X").fillet(0.8)
    except Exception:
        result = hook