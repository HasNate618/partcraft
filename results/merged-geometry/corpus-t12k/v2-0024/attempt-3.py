import cadquery as cq

# ------------------------------------------------------------------
# Oven-handle tea-towel keeper.
# Flat 2.5D part: printed lying on its back, no supports, no hardware.
# Model is in the PRINT plane (XY, thickness 8 mm along Z).
# In use the part is turned 90 deg so Z runs along the oven handle:
# the snap ring grips the bar and the pinching loop hangs below it.
# ------------------------------------------------------------------

T = 8.0                     # plate thickness (runs along the handle in use)

BORE_R      = 11.5          # 23 mm bore -> snaps onto 20-24 mm oven handles
OUT_R       = 16.5          # 5 mm ring wall
THROAT_HALF = 9.5           # 19 mm snap throat (2 mm interference/side)
TIP_TOP     = 10.5          # tips are chopped flat here, then lead-in chamfered

HOLE_R   = 12.0             # 24 mm towel hole
FIN_HW   = 16.0             # loop half width (tangent to ring OD)
BOT_CY   = -56.0            # loop bottom radiused from here
SLOT_W   = 5.5              # pinch slot width
SLOT_LEN = 30.0
SLOT_CY  = -52.0


def prism(pts):
    return cq.Workplane("XY").polyline(pts).close().extrude(T)


# ---------------- outer body: snap ring + hanging loop ----------------
ring = (cq.Workplane("XY")
        .circle(OUT_R)
        .circle(BORE_R)
        .extrude(T))

loop_r = (cq.Workplane("XY")
          .center(0, -28.0)
          .rect(2 * FIN_HW, 56.0)
          .extrude(T)
          .union(cq.Workplane("XY").center(0, BOT_CY).circle(FIN_HW).extrude(T)))

body = ring.union(loop_r)

# ---------------- snap throat ----------------
throat = prism([(-THROAT_HALF, 5.0), (THROAT_HALF, 5.0),
                (THROAT_HALF, 40.0), (-THROAT_HALF, 40.0)])
topcut = (cq.Workplane("XY")
          .center(0, (TIP_TOP + 40.0) / 2.0)
          .rect(28.0, 40.0 - TIP_TOP)
          .extrude(T))
ch_r = prism([(THROAT_HALF, TIP_TOP - 2.0),
              (THROAT_HALF + 2.0, TIP_TOP),
              (THROAT_HALF, TIP_TOP)])
ch_l = prism([(-THROAT_HALF, TIP_TOP - 2.0),
              (-THROAT_HALF - 2.0, TIP_TOP),
              (-THROAT_HALF, TIP_TOP)])

body = body.cut(throat).cut(topcut).cut(ch_r).cut(ch_l)

# ---------------- towel hole + pinch slot ----------------
big = (cq.Workplane("XY").center(0, -38.0).circle(HOLE_R).extrude(T))
slot = (cq.Workplane("XY").center(0, SLOT_CY)
        .slot2D(SLOT_LEN, SLOT_W, 90).extrude(T))

body = body.cut(big).cut(slot)

result = body