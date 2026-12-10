import cadquery as cq

# ---- Chip-bag clip: rigid slide-on clip with a tapered (wedge) slot ----
# Printed lying flat, slot opening facing down.  Length runs along X.

L          = 75.0    # clip length
V_TOP      = 10.0    # top of the straight slot section
W_MOUTH    = 4.0     # slot half-width at the mouth
W_TOP      = 1.25    # slot half-width at V_TOP
OUT_MOUTH  = 7.5     # outer half-width at the mouth
OUT_TOP    = 4.75    # outer half-width at V_TOP
CROWN      = 14.0    # outer crown apex
SLOT_CROWN = 11.5    # slot crown apex
GD         = 0.6     # grip-groove depth
GROOVES    = [(2.0, 3.0), (5.0, 6.0), (8.0, 9.0)]

def half_w(v):
    return W_MOUTH - (W_MOUTH - W_TOP) * (v / V_TOP)

# left slot face, with grip grooves notched into the wall
pts = []
for v0, v1 in GROOVES:
    pts.append((-half_w(v0), v0))
    pts.append((-half_w(v0) - GD, v0))
    pts.append((-half_w(v1) - GD, v1))
    pts.append((-half_w(v1), v1))
pts.append((-W_TOP, V_TOP))

wp = (cq.Workplane("YZ")
      .moveTo(OUT_MOUTH, 0.0)
      .lineTo(OUT_TOP, V_TOP)
      .threePointArc((0.0, CROWN), (-OUT_TOP, V_TOP))
      .lineTo(-OUT_MOUTH, 0.0)
      .lineTo(-W_MOUTH, 0.0))
for u, v in pts:
    wp = wp.lineTo(u, v)
wp = wp.threePointArc((0.0, SLOT_CROWN), (W_TOP, V_TOP))
for u, v in list(reversed(pts))[1:]:
    wp = wp.lineTo(-u, v)
wp = wp.lineTo(W_MOUTH, 0.0).close()

result = wp.extrude(L)