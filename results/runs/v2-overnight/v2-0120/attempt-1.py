import cadquery as cq

# Flexible hose collar for a dehumidifier exhaust outlet.
# Assumed dimensions (typical household dehumidifier):
#   - exhaust outlet outside diameter: 100 mm (4")
#   - flexible window-duct hose inside diameter: ~100 mm
#
# Design:
#   - Lower skirt (z 0-20): bore 100.5 mm slips over the outlet, 4 slotted
#     snap fingers with an internal bead (1.2 mm proud) that clicks behind
#     the outlet lip; conical flare up to the flange keeps it printable.
#   - Middle flange (z 20-24, OD 112 mm): seats flat against the outlet face.
#   - Upper barb (z 24-40): 99 mm stem with a 103.5 mm hose barb ridge
#     (gentle ramp on top for hose insertion, steep face below to resist
#     pull-off), lead-in taper at the very top.
#   - 94 mm through bore for airflow.

pts = [
    (52.75, 0.0),    # skirt bottom outer
    (52.75, 16.0),   # skirt outer up to flare start
    (56.0, 20.0),    # 45 deg flare out to flange (printable underside)
    (56.0, 24.0),    # flange OD 112
    (49.5, 24.0),    # flange top face in to barb stem (OD 99)
    (49.5, 32.0),    # barb stem
    (51.75, 36.0),   # barb ridge crest OD 103.5 (gentle insertion ramp)
    (49.5, 37.0),    # steep retention face
    (48.5, 40.0),    # top lead-in taper
    (47.0, 40.0),    # top rim, bore OD 94
    (47.0, 20.0),    # bore down to flange underside
    (50.25, 20.0),   # step out to skirt bore (100.5 mm)
    (50.25, 16.8),   # skirt bore up to bead retention face
    (49.05, 16.0),   # snap bead crest (1.2 mm proud)
    (50.25, 12.0),   # bead insertion ramp
    (50.25, 0.0),    # skirt bore down to bottom
]

result = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))

# Cut 4 slots to form flexible snap fingers in the skirt
for ang in (0, 90, 180, 270):
    slot = (
        cq.Workplane("XY")
        .box(12, 3, 19, centered=(True, True, False))
        .translate((50, 0, -0.5))
        .rotate((0, 0, 0), (0, 0, 1), ang)
    )
    result = result.cut(slot)