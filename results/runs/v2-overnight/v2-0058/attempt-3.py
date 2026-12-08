import cadquery as cq
import math

# Small GT2 timing pulley for a NEMA 17 stepper (5 mm shaft), 20 teeth, for 6 mm GT2 belt.
# Dimensions (mm):
#   teeth          : 20, GT2 pitch 2 mm  -> pitch dia = 20*2/pi = 12.732
#   outside dia    : pitch dia - 2*PLD (0.254) = 12.224
#   belt groove    : 7 mm wide (fits 6 mm belt), tooth depth ~0.75
#   flanges        : 16 mm dia x 1 mm thick, one each side of the belt groove
#   bore           : 5 mm through for the stepper shaft
#   total length   : 7 + 2*1 = 9 mm

N_TEETH = 20
PITCH = 2.0
PD = N_TEETH * PITCH / math.pi          # pitch diameter 12.732
OD = PD - 2 * 0.254                     # outside diameter 12.224
BELT_W = 7.0
FLANGE_T = 1.0
FLANGE_D = 16.0
BORE_D = 5.0
TOTAL_H = BELT_W + 2 * FLANGE_T
GROOVE_R = 0.75                         # tooth-gap cutter radius
GROOVE_CX = OD / 2                      # groove centers on the outside-radius circle

# Main body: belt section + both flanges as one stack
result = (
    cq.Workplane("XY")
    .circle(OD / 2).extrude(TOTAL_H)
    .faces(">Z").workplane().circle(FLANGE_D / 2).extrude(-FLANGE_T)
    .faces("<Z").workplane().circle(FLANGE_D / 2).extrude(-FLANGE_T)
)

# Cut the 20 tooth gaps, only through the belt groove (not through the flanges)
grooves = (
    cq.Workplane("XY", origin=(0, 0, FLANGE_T))
    .polarArray(GROOVE_CX, 0, 360, N_TEETH)
    .circle(GROOVE_R)
    .extrude(BELT_W)
)
result = result.cut(grooves)

# Central bore for the motor shaft, with small lead-in chamfers at both ends
bore_cutter = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .circle(BORE_D / 2).extrude(TOTAL_H + 2)
    .union(
        cq.Workplane("XY").circle(BORE_D / 2 + 0.4)
        .workplane(offset=0.4).circle(BORE_D / 2).loft()
    )
    .union(
        cq.Workplane("XY", origin=(0, 0, TOTAL_H - 0.4))
        .circle(BORE_D / 2).workplane(offset=0.4).circle(BORE_D / 2 + 0.4).loft()
    )
)
result = result.cut(bore_cutter)

print("Bounding box:", result.val().BoundingBox().xlen,
      result.val().BoundingBox().ylen,
      result.val().BoundingBox().zlen)