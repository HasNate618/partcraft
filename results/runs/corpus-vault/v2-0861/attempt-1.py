import cadquery as cq

# --- dimensions (mm) ---
OD = 25.0          # outer diameter
L = 8.0            # overall length
BORE = 6.5         # through bore
CSK_D = 12.0       # countersink top diameter
CSK_DEPTH = 3.0    # countersink depth
CHAM = 1.0         # chamfer on the opposite (bottom) edge

ro = OD / 2.0      # 12.5
ri = BORE / 2.0    # 3.25
rc = CSK_D / 2.0   # 6.0

# Closed half-profile in the XZ plane: (radius, height)
profile = [
    (ri, 0.0),            # bottom, bore edge
    (ro - CHAM, 0.0),     # bottom face out to chamfer start
    (ro, CHAM),           # 1 mm chamfer up the outer wall
    (ro, L),              # outer wall to top face
    (rc, L),              # top face out to countersink rim (12 dia)
    (ri, L - CSK_DEPTH),  # countersink cone down to 6.5 dia at 3 deep
]

result = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0, 0), (0, 1))
)

# report basic checks
bb = result.val().BoundingBox()
print("bbox:", bb.xlen, bb.ylen, bb.zlen)
print("volume:", result.val().Volume())
print("solids:", len(result.solids().vals()))