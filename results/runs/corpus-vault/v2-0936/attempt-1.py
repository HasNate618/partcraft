import cadquery as cq

# ---------------- parameters (mm) ----------------
BORE_D    = 18.0   # through bore
BODY_D    = 26.0   # shaft body outside diameter
LENGTH    = 25.0   # overall length (flange included)
FLANGE_D  = 40.0   # flange outside diameter
FLANGE_T  = 4.0    # flange thickness
BOLT_D    = 3.5    # bolt hole diameter
BOLT_BC   = 32.0   # bolt circle diameter
CH        = 1.0    # chamfer size

rb  = BORE_D / 2.0
rbo = BODY_D / 2.0
rf  = FLANGE_D / 2.0
rh  = BOLT_D / 2.0
rc  = BOLT_BC / 2.0

# half section profile in the XZ plane: (radius, z), chamfers included
profile_pts = [
    (rb,         CH),            # bore wall, bottom chamfer end
    (rb + CH,    0.0),           # flange bottom face inner edge
    (rf - CH,    0.0),           # flange bottom face outer edge
    (rf,         CH),            # flange OD, bottom chamfer end
    (rf,         FLANGE_T - CH), # flange OD, top chamfer start
    (rf - CH,    FLANGE_T),      # flange top face outer edge
    (rbo,        FLANGE_T),      # flange top face -> body
    (rbo,        LENGTH - CH),   # body OD, top chamfer start
    (rbo - CH,   LENGTH),        # body top face outer edge
    (rb + CH,    LENGTH),        # body top face inner edge
    (rb,         LENGTH - CH),   # bore wall, top chamfer end
]

spacer = (
    cq.Workplane("XZ")
    .polyline(profile_pts)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)

# four bolt holes through the flange on a 32 mm bolt circle
bolt_holes = (
    cq.Workplane("XY")
    .polarArray(rc, 0.0, 360.0, 4)
    .circle(rh)
    .extrude(LENGTH + 2.0)
    .translate((0, 0, -1.0))
)

result = spacer.cut(bolt_holes)