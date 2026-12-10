import cadquery as cq
import math

# ------------------------------------------------------------------
# Treadmill phone stand - a reclined cradle that sits on the console
# shelf or tray: flat anti-slip base, low front lip with a central
# charge-cable notch, a 20 deg reclined back panel, short side rails
# to stop lateral drift, and two through-slots in the base so it can
# be lashed to a treadmill rail with a zip tie if wanted.
# ------------------------------------------------------------------

# ---- parameters (mm) ---------------------------------------------
W        = 190.0                 # overall width (landscape phone + rails)
D        = 110.0                 # base depth
BASE_T   = 6.0                   # base thickness
LIP_D    = 18.0                  # front lip depth (Y)
LIP_H    = 16.0                  # front lip height (kept low: screen stays clear)
RAIL_W   = 8.0                   # side rail width
RAIL_H   = 20.0                  # side rail height
RAIL_L   = 62.0                  # side rail length
TILT     = math.radians(20.0)    # back panel recline from vertical
PANEL_L  = 160.0                 # back panel length along its slope
PANEL_T  = 9.0                   # back panel thickness
SUP_Y    = 34.0                  # panel front face meets base top here
NOTCH_W  = 26.0                  # cable notch width

s, c = math.sin(TILT), math.cos(TILT)

# ---- flat base ---------------------------------------------------
base = cq.Workplane("XY").box(W, D, BASE_T).translate((0, D / 2.0, BASE_T / 2.0))

# ---- low front lip -----------------------------------------------
lip = (cq.Workplane("XY")
       .box(W, LIP_D, LIP_H - BASE_T)
       .translate((0, LIP_D / 2.0, (BASE_T + LIP_H) / 2.0)))

# ---- side rails --------------------------------------------------
rails = (cq.Workplane("XY")
         .pushPoints([(W / 2.0 - RAIL_W / 2.0, LIP_D / 2.0 + RAIL_L / 2.0),
                      (-(W / 2.0 - RAIL_W / 2.0), LIP_D / 2.0 + RAIL_L / 2.0)])
         .box(RAIL_W, RAIL_L, RAIL_H - BASE_T)
         .translate((0, 0, (BASE_T + RAIL_H) / 2.0)))

# ---- reclined back panel -----------------------------------------
ext = BASE_T / c                                   # run from base top to floor
p1 = (SUP_Y - ext * s, 0.0)
p2 = (SUP_Y + PANEL_L * s, BASE_T + PANEL_L * c)   # front face, top
p3 = (p2[0] + PANEL_T * c, p2[1] - PANEL_T * s)    # rear face, top
p4 = (p3[0] - (p3[1] / c) * s, 0.0)                # rear face, floor level

panel = (cq.Workplane("YZ")
         .polyline([p1, p2, p3, p4]).close()
         .extrude(W / 2.0, both=True))

result = base.union(lip).union(rails).union(panel)

# ---- central charge-cable notch through the lip ------------------
result = result.cut(cq.Workplane("XY")
                    .box(NOTCH_W, LIP_D + 4.0, LIP_H)
                    .translate((0, LIP_D / 2.0, (BASE_T + LIP_H) / 2.0)))

# ---- two strap slots through the base ----------------------------
result = result.cut(cq.Workplane("XY")
                    .pushPoints([(45.0, 99.0), (-45.0, 99.0)])
                    .box(14.0, 10.0, BASE_T + 4.0)
                    .translate((0, 0, BASE_T / 2.0)))

# ---- soften edges -------------------------------------------------
for r in (5.0, 3.0, 1.5):
    try:
        result = result.edges("|Z").fillet(r)
        break
    except Exception:
        continue

for r in (4.0, 2.5, 1.5):
    try:
        result = result.faces(">Z").edges("not |Z").fillet(r)
        break
    except Exception:
        continue

result = result.clean()