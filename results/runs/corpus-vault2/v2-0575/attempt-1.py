import cadquery as cq
from math import tan, sin, cos, radians

# ---------- parameters (mm) ----------
W        = 300.0    # overall width (X)
DEPTH    = 160.0    # base depth (Y)
BASE_T   = 5.0      # base plate thickness (Z)
WALL     = 5.0      # wall / panel thickness
BACK_H   = 200.0    # overall height at the top of the back panel
ANGLE    = 75.0     # book rest angle measured from the horizontal
TILT     = 90.0 - ANGLE     # panel tilt from vertical (15 deg)
LEDGE_H  = 15.0     # ledge height above the base top
LEG_W    = 30.0     # rear prop leg width (X)
LEG_FOOT = 30.0     # rear prop leg foot depth (Y)
EMBED    = 1.0      # boolean overlap
LEG_TOP  = 160.0    # z where the leg's rear edge meets the panel
LEG_BOT  = 145.0    # z where the leg's front edge meets the panel

t  = radians(TILT)
st, ct, tt = sin(t), cos(t), tan(t)

# ---------- 1. base plate: 300 x 160 x 5, flat on the bed ----------
base = cq.Workplane("XY").box(W, DEPTH, BASE_T, centered=(True, False, False))

# ---------- 2. front ledge / book stop ----------
ledge = (cq.Workplane("XY", origin=(0, 0, BASE_T - EMBED))
         .box(W, WALL, LEDGE_H, centered=(True, False, False)))

# ---------- 3. tilted back panel (book rest) ----------
yf = WALL                    # front face of the panel at its foot
zb = BASE_T - EMBED          # bottom face of the panel (sunk 1 mm into base)
L  = (BACK_H - zb) / ct      # panel length along its own axis
y_back_bot = yf + WALL / ct  # rear face of the panel at its foot

p1 = (yf, zb)
p2 = (y_back_bot, zb)
p3 = (y_back_bot + L * st, BACK_H)
p4 = (yf + L * st, BACK_H)

panel = (cq.Workplane("YZ", origin=(-W / 2, 0, 0))
         .polyline([p1, p2, p3, p4]).close()
         .extrude(W))

# ---------- 4. rear prop leg ----------
def on_panel(z):
    """point on the rear face of the back panel at height z"""
    return (y_back_bot + (z - zb) * tt, z)

tip_a = on_panel(LEG_TOP)   # rear edge of the leg lands here
tip_b = on_panel(LEG_BOT)   # front edge of the leg lands here
emb = 3.0                   # sink both tips into the panel for a solid union
tip_a = (tip_a[0] - emb * ct, tip_a[1] + emb * st)
tip_b = (tip_b[0] - emb * ct, tip_b[1] + emb * st)

leg = (cq.Workplane("YZ", origin=(-LEG_W / 2, 0, 0))
       .polyline([(DEPTH - LEG_FOOT, BASE_T - EMBED),
                  (DEPTH, BASE_T - EMBED),
                  tip_a, tip_b]).close()
       .extrude(LEG_W))

# ---------- combine into one connected solid ----------
result = base.union(ledge).union(panel).union(leg)