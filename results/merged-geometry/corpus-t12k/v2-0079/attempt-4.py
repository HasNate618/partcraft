import cadquery as cq

# ---------------------------------------------------------------------------
# Monitor-top headphone hook
#   A compliant U-clamp straddles the top edge of the monitor; in front of the
#   bezel a 45 deg arm sweeps forward/up and ends in a short upturned lip, so
#   the headphone headband hangs in the corner between the front plate and the
#   arm.  The whole part is one 2D profile extruded along X, so it also prints
#   perfectly lying on its side (X vertical).
#   Frame: +Z up, +Y towards the back of the monitor, X = width.
#   The monitor's top edge plane is Z = 0.
# ---------------------------------------------------------------------------

W      = 34.0      # width along the monitor's top edge
GAP    = 15.0      # clear cavity for the panel edge
T_FR   = 3.5       # front plate thickness (also the hook arm thickness)
T_BK   = 2.5       # rear (compliant) arm thickness
BRIDGE = 4.0       # top bridge thickness (Z = 0 .. 4)
Z_H    = -34.0     # bottom of the front plate
Z_BK   = -32.0     # bottom of the rear arm
RUN    = 26.0      # horizontal reach of the hook arm
LIP    = 9.0       # height of the upturned lip above the arm end
RIB    = 1.3       # how far the grip rib stands into the cavity

yf  = -GAP / 2.0        # -7.5  front inner face
yb  =  GAP / 2.0        # +7.5  rear inner face
yfo = yf - T_FR         # -11.0 front outer face / cradle wall
ybo = yb + T_BK         # +10.0 rear outer face

pz   = Z_H + T_FR                  # arm top surface starts at the cradle
qz   = pz + RUN                    # arm top surface at its far end (45 deg)
uye  = yfo - RUN                   # far end of the arm, Y
pts = [
    (yfo, BRIDGE),              # front outer face up to the top bridge
    (ybo, BRIDGE),              # top bridge
    (ybo, Z_BK),                # rear outer face down
    (yb,  Z_BK),                # rear arm bottom
    (yb,  -30.0),               # grip rib, lower flank
    (yb - RIB, -26.0),          # grip rib crest
    (yb,  -22.0),               # grip rib, upper flank
    (yb,  0.0),                 # rear inner face up
    (yf,  0.0),                 # bridge underside = panel seat
    (yf,  Z_H),                 # front inner face down
    (yfo, Z_H),                 # front plate bottom
    (uye, Z_H + RUN),           # hook arm underside, 45 deg up and forward
    (uye, qz),                  # arm end face
    (uye, qz + LIP),            # hook lip, outer face up
    (uye + T_FR, qz + LIP),     # lip top
    (uye + T_FR, pz + RUN - T_FR),  # lip inner face down onto the arm
    (yfo, pz),                  # arm top surface back to the cradle
]

hook = (
    cq.Workplane("YZ")
    .polyline(pts)
    .close()
    .extrude(W)
    .translate((-W / 2.0, 0, 0))
)

# soften every silhouette edge running along X
try:
    result = hook.edges("|X").fillet(1.2)
except Exception:
    try:
        result = hook.edges("|X").fillet(0.8)
    except Exception:
        result = hook