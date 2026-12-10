import cadquery as cq

# ---------------------------------------------------------------
# Piano sheet-music keeper: a spring clamp that grips the bottom
# edge of the music desk and adds a deep front ledge so the pages
# cannot slide off the tilted desk.
# Print orientation as modelled (Z up) needs no supports: every
# wall is vertical and stands on the flat base plate.
# ---------------------------------------------------------------

W = 100.0          # overall width  (X)
BASE_H = 4.0       # base plate thickness (Z)
LIP_TOP = 16.0     # top of the front page lip
LEDGE_OUT = -18.0  # outer edge of the ledge (Y)
LIP_IN = -15.0     # inner face of the front lip
FRONT_Y0 = -3.0    # front jaw plate outer face (page side)
FRONT_H = 48.0     # height of the front jaw
SLOT_Y = 3.6       # nominal panel slot (desk thickness ~4-7mm)
BACK_Y = 6.6       # back jaw outer face
BACK_H = 40.0      # height of back jaw fingers

# ---- main full-width body (cross-section drawn in the YZ plane) ----
main_pts = [
    (LEDGE_OUT, 0.0),
    (LEDGE_OUT, LIP_TOP),
    (LIP_IN, LIP_TOP),
    (LIP_IN, BASE_H),          # ledge floor the pages stand on
    (FRONT_Y0, BASE_H),
    (FRONT_Y0, FRONT_H),       # front jaw (pages lean on this face)
    (0.0, FRONT_H),
    (0.0, BASE_H),             # jaw inner face
    (BACK_Y, BASE_H),          # seat for the desk panel
    (BACK_Y, 0.0),
]
main = cq.Workplane("YZ").polyline(main_pts).close().extrude(W / 2.0, both=True)

# ---- three springy back-jaw fingers with a lead-in ramp ----
finger_pts = [
    (SLOT_Y, 2.0),
    (BACK_Y, 2.0),
    (BACK_Y, BACK_H),
    (SLOT_Y, BACK_H - 8.0),    # ramp so the desk edge slides in
]
FW = 18.0
fingers = []
for xc in (-34.0, 0.0, 34.0):
    f = (cq.Workplane("YZ")
         .polyline(finger_pts).close()
         .extrude(FW / 2.0, both=True)
         .translate(cq.Vector(xc, 0, 0)))
    fingers.append(f.val())

fused = main.val().fuse(*fingers).clean()
part = cq.Workplane("XY").add(fused)

# soften the edges the paper and fingers touch
part = (part
        .edges(cq.selectors.BoxSelector((-W / 2 - 1, LEDGE_OUT - 1, LIP_TOP - 0.2),
                                        (W / 2 + 1, LIP_IN + 1, LIP_TOP + 1)))
        .fillet(1.0)
        .edges(cq.selectors.BoxSelector((-W / 2 - 1, FRONT_Y0 - 1, FRONT_H - 0.2),
                                        (W / 2 + 1, 1, FRONT_H + 1)))
        .fillet(1.2))

solids = part.val().Solids()
assert len(solids) == 1, len(solids)
result = cq.Workplane("XY").add(solids[0])