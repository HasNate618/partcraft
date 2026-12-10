import cadquery as cq

# Dimensions (mm)
BORE_R = 4.0        # 8 mm bore
BODY_R = 7.0        # 14 mm OD
FLANGE_R = 11.0     # 22 mm shoulder OD
FLANGE_T = 3.0      # shoulder thickness
LENGTH = 20.0       # overall length
CHAM = 1.0          # chamfer on both bore mouths

# Closed profile in the XZ plane (local x = radius, local y = height)
pts = [
    (BORE_R + CHAM, 0.0),               # bottom face, outer edge of bore chamfer
    (FLANGE_R, 0.0),                    # shoulder bottom outer
    (FLANGE_R, FLANGE_T),               # shoulder top outer
    (BODY_R, FLANGE_T),                 # body starts
    (BODY_R, LENGTH),                   # top outer
    (BORE_R + CHAM, LENGTH),            # top face, chamfer outer edge
    (BORE_R, LENGTH - CHAM),            # top bore chamfer
    (BORE_R, CHAM),                     # bore wall
    (BORE_R + CHAM, 0.0),               # bottom bore chamfer
]

result = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .revolve(360.0, (0, 0, 0), (0, 1, 0))
)