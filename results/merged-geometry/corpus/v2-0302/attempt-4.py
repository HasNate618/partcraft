import cadquery as cq

# ---------------- dimensions (mm) ----------------
TRAY_RO   = 45.0    # drip tray outer radius
TRAY_TOP  = 14.0    # drip tray rim height
TRAY_FLOOR= 3.0     # drip tray floor thickness
TRAY_RI   = 42.0    # drip tray inner radius (wall 3)
STEM_R    = 18.0    # pedestal stem outer radius
POT_Z0    = 12.0    # underside plane of the pot body
POT_R0    = 26.0    # pot outer radius at the underside
POT_Z1    = 54.0    # pot rim height
POT_R1    = 35.0    # pot outer radius at the rim
POT_WALL  = 4.0     # pot wall thickness
POT_FLOOR = 4.0     # pot floor thickness (inner floor at 16)
STEM_CAV  = 10.0    # hollow stem cavity radius (drain passage)

# ---------------- closed profile, revolved about Z ----------------
# (radius, height) pairs, single closed loop -> watertight solid of revolution
profile = [
    (0.0,               0.0),                 # axis, tray floor bottom
    (TRAY_RO - 2.0,     0.0),                 # tray bottom (elephant-foot chamfer)
    (TRAY_RO,           2.0),
    (TRAY_RO,           TRAY_TOP - 1.5),      # tray outer wall
    (TRAY_RO - 1.5,     TRAY_TOP),            # tray rim chamfer
    (TRAY_RI,           TRAY_TOP),            # tray rim top
    (TRAY_RI,           TRAY_FLOOR),          # tray inner wall
    (STEM_R,            TRAY_FLOOR),          # tray floor
    (STEM_R,            POT_Z0),              # pedestal stem
    (POT_R0 - 1.0,      POT_Z0),              # pot underside
    (POT_R0,            POT_Z0 - 1.0),        # underside chamfer
    (POT_R1 - 1.0,      POT_Z1 - 2.0),        # pot outer taper
    (POT_R1,            POT_Z1),              # rim flare
    (POT_R1 - POT_WALL, POT_Z1),              # rim top face
    (POT_R0 - POT_WALL, POT_Z0 + POT_FLOOR),  # inner taper
    (0.0,               POT_Z0 + POT_FLOOR),  # inner floor
]

body = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# ---------------- hollow stem: drainage passage to the tray ----------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=TRAY_FLOOR - 1.0)
    .circle(STEM_CAV)
    .extrude((POT_Z0 + 0.2) - (TRAY_FLOOR - 1.0))
)

# ---------------- drainage holes through the pot floor ----------------
drain = (
    cq.Workplane("XY")
    .workplane(offset=POT_Z0 - 2.0)
    .circle(3.5)
    .extrude(POT_FLOOR + 4.0)
    .union(
        cq.Workplane("XY")
        .workplane(offset=POT_Z0 - 2.0)
        .pushPoints([(6.25, 0.0), (-6.25, 0.0), (0.0, 6.25), (0.0, -6.25)])
        .circle(1.25)
        .extrude(POT_FLOOR + 4.0)
    )
)

result = body.cut(cavity).cut(drain)

# soften the pot rim (temporarily disabled to isolate thin-wall reading)
# result = result.faces(">Z").edges().fillet(1.0)

result = result.clean()