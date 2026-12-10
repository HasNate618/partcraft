import cadquery as cq

# ---------------------------------------------------------------------------
# Ventilated laptop stand - wedge with slatted deck
#   X = width, Y = depth (front of desk at y=0), Z = up
#   The whole part is built in its print orientation: bottom flat on the bed,
#   every internal wall is vertical, every top surface is either the 18 deg
#   sloped deck or a horizontal top -> no supports required.
# ---------------------------------------------------------------------------
W       = 220.0    # overall width
D       = 200.0    # base depth
H       = 75.0     # height of the rear of the deck
front_h = 10.0     # height of the sloped deck at the front edge
lip_t   = 8.0      # front lip thickness (Y)
lip_top = 26.0     # top of the front lip (16 mm proud of the deck -> holds laptop)
rail_t  = 10.0     # side rail wall thickness
slat_t  = 6.0      # deck slat wall thickness
n_slats = 5        # internal slats
rear_t  = 8.0      # rear cross bar thickness (Y)
rear_h  = 18.0     # rear cross bar height (kept low so hot air can escape)

# ---- solid wedge (trapezoid profile extruded across the width) -------------
prof = [(0.0, 0.0), (D, 0.0), (D, H), (0.0, front_h)]
stand = cq.Workplane("YZ").polyline(prof).close().extrude(W / 2.0, both=True)

# ---- front lip -------------------------------------------------------------
lip = cq.Workplane("XY").box(W, lip_t, lip_top, centered=(True, False, False))
stand = stand.union(lip)

# ---- ventilation channels between the slats --------------------------------
interior = W - 2.0 * rail_t                       # 200
gap = (interior - n_slats * slat_t) / (n_slats + 1)
cuts = []
for i in range(n_slats + 1):
    x0 = -interior / 2.0 + i * (gap + slat_t)
    c = (cq.Workplane("XY")
         .box(gap, D - lip_t - rear_t, H + 10.0, centered=(False, False, False))
         .translate((x0, lip_t, -2.0)))
    cuts.append(c)
for c in cuts:
    stand = stand.cut(c)

# ---- cable notch through the rear cross bar --------------------------------
notch = (cq.Workplane("XY")
         .box(24.0, rear_t + 6.0, 10.0, centered=(True, False, False))
         .translate((0.0, D - rear_t - 3.0, -1.0)))
stand = stand.cut(notch)

# ---- shallow recesses for self-adhesive rubber feet -----------------------
for sgn in (-1.0, 1.0):
    for yy in (16.0, D - 16.0):
        pad = (cq.Workplane("XY")
               .circle(4.0)
               .extrude(3.0)
               .translate((sgn * (W / 2.0 - rail_t / 2.0), yy, -1.0)))
        stand = stand.cut(pad)

# ---- soften the outer vertical corners ------------------------------------
try:
    ves = [e for e in stand.edges("|Z").vals() if abs(e.Center().x) > 104.0]
    if ves:
        stand = stand.newObject(ves).fillet(3.0)
except Exception:
    pass

# ---- soften the top edges of the front lip (no sharp rim on the laptop) ----
try:
    le = [e for e in stand.edges("|X").vals()
          if e.Center().z > lip_top - 0.4 and e.Center().y < lip_t + 0.4]
    if le:
        stand = stand.newObject(le).fillet(2.0)
except Exception:
    pass

result = stand