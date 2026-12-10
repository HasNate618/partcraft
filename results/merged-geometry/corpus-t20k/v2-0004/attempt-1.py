import cadquery as cq

# ---- dimensions (mm) -------------------------------------------------
WIDTH   = 160.0   # across the ramp (X) - wide enough for a 340mm robot
RUN     = 110.0   # total length along the climb (Y)
RISE    = 15.0    # rug edge height to clear (Z)
LANDING = 25.0    # flat top landing that meets the rug top surface
NOSE    = 1.2     # lead-in thickness at the bottom (printable lip)
RC      = 5.0     # fillet radius on the two back (rug-side) corners

# ---- 2D side profile in (u,v) = (Y,Z) --------------------------------
# flat floor nose -> eased concave-up climb -> flat landing at rug height
# -> rounded back corners -> flat bottom
prof = (
    cq.Workplane("YZ")
    .moveTo(0, 0)
    .lineTo(RUN - RC, 0)                                  # bottom
    .threePointArc((RUN - RC + RC * 0.70711, RC - RC * 0.70711),
                   (RUN, RC))                             # bottom back corner
    .lineTo(RUN, RISE - RC)                               # back face (vs rug edge)
    .threePointArc((RUN - RC + RC * 0.70711, RISE - RC + RC * 0.70711),
                   (RUN - RC, RISE))                      # top back corner
    .lineTo(RUN - LANDING, RISE)                          # flat landing
    .threePointArc((35.0, 6.0), (0.0, NOSE))              # eased climb surface
    .lineTo(0, 0)                                         # nose face
    .close()
)

ramp = prof.extrude(WIDTH).translate((-WIDTH / 2.0, 0, 0))

result = ramp