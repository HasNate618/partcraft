import cadquery as cq

L = 184.0          # overall length (X)
H = 46.0           # overall height (Y)
TH = 6.0           # plate thickness (Z) - printed flat on the bed
PITCH = 16.0       # slot pitch
N = 11             # number of slots
X0 = 12.0          # first slot centre
SEAT_R = 3.7       # cable seat radius
SEAT_CY = 22.0     # seat centre height
NECK_Y = 27.0      # height of the narrow retaining neck
NECK_HW = 3.1      # half width at the neck  -> 6.2 mm gap
MOUTH_HW = 6.4     # half width of the flared mouth (tool runs past the top edge)
EXIT_Y = H + 12.0

# ---------------- main plate ----------------
plate = cq.Workplane("XY").box(L, H, TH, centered=False)

# ---------------- keyhole style comb slots ----------------
for i in range(N):
    xc = X0 + i * PITCH
    # round cable seat
    plate = plate.cut(cq.Workplane("XY").center(xc, SEAT_CY).circle(SEAT_R).extrude(TH))
    # flared funnel with a narrow retaining neck
    funnel = (
        cq.Workplane("XY")
        .moveTo(xc - SEAT_R, SEAT_CY)
        .lineTo(xc - NECK_HW, NECK_Y)
        .lineTo(xc - MOUTH_HW, EXIT_Y)
        .lineTo(xc + MOUTH_HW, EXIT_Y)
        .lineTo(xc + NECK_HW, NECK_Y)
        .lineTo(xc + SEAT_R, SEAT_CY)
        .close()
        .extrude(TH)
    )
    plate = plate.cut(funnel)

result = plate