import cadquery as cq
import math

# Knurled machine knob, all dimensions in mm
# Overall height 18; grip band 32 dia; base flares to 36 dia
# 24 vertical scallops on grip band; 6 deep top recess (24 dia)
# 9 dia x 12 deep axial pocket for brass M6 threaded insert

H = 18.0            # total height
R_BASE = 18.0       # base radius (36 dia)
R_BAND = 16.0       # grip band radius (32 dia)
H_FLANGE = 3.0      # straight flange height
H_CONE = 2.0        # flare transition height
N_SCALLOPS = 24
SC_R = 1.8          # scallop cutter radius
SC_DEPTH = 0.8      # scallop depth into band
RECESS_D = 24.0     # top recess diameter (chosen)
RECESS_DEPTH = 6.0
POCKET_D = 9.0      # M6 insert pocket diameter
POCKET_DEPTH = 12.0

# Base flange, conical flare, and grip band
result = cq.Workplane("XY").circle(R_BASE).extrude(H_FLANGE)
result = result.union(
    cq.Workplane("XY").workplane(offset=H_FLANGE)
    .circle(R_BASE).workplane(offset=H_CONE).circle(R_BAND).loft()
)
result = result.union(
    cq.Workplane("XY").workplane(offset=H_FLANGE + H_CONE)
    .circle(R_BAND).extrude(H - H_FLANGE - H_CONE)
)

# 24 vertical scallops around the grip band
band_top = H
band_bot = H_FLANGE + H_CONE
sc_center_r = R_BAND + SC_R - SC_DEPTH
pts = [
    (sc_center_r * math.cos(2 * math.pi * i / N_SCALLOPS),
     sc_center_r * math.sin(2 * math.pi * i / N_SCALLOPS))
    for i in range(N_SCALLOPS)
]
scallops = (
    cq.Workplane("XY").workplane(offset=band_bot)
    .pushPoints(pts).circle(SC_R).extrude(band_top - band_bot)
)
result = result.cut(scallops)

# 6 mm deep recess in the top face
recess = (
    cq.Workplane("XY").workplane(offset=H - RECESS_DEPTH)
    .circle(RECESS_D / 2).extrude(RECESS_DEPTH)
)
result = result.cut(recess)

# 9 mm dia x 12 mm deep pocket for brass M6 insert, centred on axis
pocket = (
    cq.Workplane("XY").workplane(offset=H - POCKET_DEPTH)
    .circle(POCKET_D / 2).extrude(POCKET_DEPTH)
)
result = result.cut(pocket)

print("valid:", result.val().isValid())
print("bbox:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)