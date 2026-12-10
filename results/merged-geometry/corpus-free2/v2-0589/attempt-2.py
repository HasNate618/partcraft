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
k = 0.70711 * SEAT_R
for i in range(N):
    xc = X0 + i * PITCH
    slot = (
        cq.Workplane("XY")
        .moveTo(xc, SEAT_CY - SEAT_R)
        .threePointArc((xc + SEAT_R, SEAT_CY), (xc + k, SEAT_CY - k))
        .lineTo(xc + NECK_HW, NECK_Y)
        .lineTo(xc + MOUTH_HW, EXIT_Y)
        .lineTo(xc - MOUTH_HW, EXIT_Y)
        .lineTo(xc - NECK_HW, NECK_Y)
        .lineTo(xc - SEAT_R, SEAT_CY)
        .threePointArc((xc, SEAT_CY - SEAT_R), (xc - k, SEAT_CY - k))
        .close()
        .extrude(TH)
    )
    plate = plate.cut(slot)

# ---------------- mounting holes (M4) with counterbores ----------------
for x in (X0, X0 + (N - 1) * PITCH):
    plate = plate.cut(cq.Workplane("XY").center(x, 7.5).circle(2.15).extrude(TH))
    plate = plate.cut(
        cq.Workplane("XY").workplane(offset=TH - 3.0).center(x, 7.5).circle(4.0).extrude(4.0)
    )

# ---------------- zip-tie slot ----------------
plate = plate.cut(cq.Workplane("XY").center(92.0, 7.5).rect(9.0, 4.0).extrude(TH))

result = plate.clean()