import cadquery as cq
import math

# ------------------------------------------------------------------
# Treadmill phone stand - a reclined cradle that sits on the console
# shelf: flat anti-slip base, front lip (with cable notch), 20 deg
# reclined back panel, side rails to stop lateral drift, and two
# slots in the base for a zip tie / velcro strap.
# ------------------------------------------------------------------

# ---- parameters (mm) ---------------------------------------------
W        = 190.0            # overall width  (fits a 160 mm landscape phone)
D        = 110.0            # base depth
BASE_T   = 6.0              # base thickness
LIP_D    = 18.0             # front lip depth (Y)
LIP_H    = 26.0             # front lip top height
RAIL_W   = 8.0              # side rail width
RAIL_H   = 20.0             # side rail top height
RAIL_L   = 62.0             # side rail length
TILT     = math.radians(20.0)   # back panel recline from vertical
PANEL_L  = 150.0            # back panel length along its slope
PANEL_T  = 10.0             # back panel thickness
NOTCH_W  = 26.0             # cable notch width
SUP_Y    = 30.0             # where panel front face meets the base top

s, c = math.sin(TILT), math.cos(TILT)

# ---- flat base ---------------------------------------------------
base = cq.Workplane("XY").box(W, D, BASE_T).translate((0, D / 2.0, BASE_T / 2.0))

# ---- front lip ---------------------------------------------------
lip = (cq.Workplane("XY")
       .box(W, LIP_D, LIP_H - BASE_T)
       .translate((0, LIP_D / 2.0, (BASE_T + LIP_H) / 2.0)))

# ---- side rails --------------------------------------------------
rails = (cq.Workplane("XY")
         .pushPoints([(W / 2.0 - RAIL_W / 2.0, RAIL_L / 2.0 + LIP_D / 2.0),
                      (-(W / 2.0 - RAIL_W / 2.0), RAIL_L / 2.0 + LIP_D / 2.0)])
         .box(RAIL_W, RAIL_L, RAIL_H - BASE_T)
         .translate((0, 0, (BASE_T + RAIL_H) / 2.0)))

# ---- reclined back panel -----------------------------------------
ext = BASE_T / c                                   # down the face to Z=0
p1 = (SUP_Y - ext * s, 0.0)                        # front face, floor level
p2 = (SUP_Y + PANEL_L * s, BASE_T + PANEL_L * c)   # front face, top
p3 = (p2[0] + PANEL_T * c, p2[1] - PANEL_T * s)    # rear face, top
p4 = (p3[0] - (p3[1] / c) * s, 0.0)                # rear face, floor level

panel = (cq.Workplane("YZ")
         .polyline([p1, p2, p3, p4]).close()
         .extrude(W / 2.0, both=True))

result = base.union(lip).union(rails).union(panel)

# ---- central cable notch through the lip -------------------------
result = result.cut(cq.Workplane("XY")
                    .box(NOTCH_W, LIP_D + 2.0, LIP_H - BASE_T + 2.0)
                    .translate((0, LIP_D / 2.0, (BASE_T + LIP_H) / 2.0 + 1.0)))

# ---- two strap slots through the base ----------------------------
strap = (cq.Workplane("XY")
         .pushPoints([(40.0, 94.0), (-40.0, 94.0)])
         .box(16.0, 12.0, BASE_T + 4.0)
         .translate((0, 0, BASE_T / 2.0)))
result = result.cut(strap)

# ---- soften edges -------------------------------------------------
for r in (5.0, 3.0, 1.5):
    try:
        result = result.edges("|Z").fillet(r)
        break
    except Exception:
        continue

# round the top edge of the reclined back panel
for r in (4.0, 2.5, 1.5):
    try:
        result = result.faces(">Z").edges("not |Z").fillet(r)
        break
    except Exception:
        continue

result = result.clean()