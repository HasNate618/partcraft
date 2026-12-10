import cadquery as cq
from math import sqrt

# ---- print orientation: Z = up (also the wall normal); Y = out from the wall ----
T = 8.0                 # arm / ring thickness
PW, PH, PT = 36.0, 60.0, 8.0   # wall plate width (X), height (Z), thickness (Y)
AH = 11.0               # arm half width
RCY = 68.0              # umbrella-ring centre, distance from wall face
ROR, RIR = 27.0, 20.0   # ring outer / inner radius (42 mm hole)
AR = 25.0               # arm end arc radius (2 mm bite into the ring)
Y1 = RCY - sqrt(AR * AR - AH * AH)
M = 6.0                 # plate corner radius
MX, MY = PW / 2 - M, PH - M
K = M * 0.70710678

# front elevation plane: local x -> X, local y -> Z, extrude along -Y (from Y=8 to Y=0)
front = cq.Plane(origin=(0, PT, 0), xDir=(1, 0, 0), normal=(0, -1, 0))

plate = (
    cq.Workplane(front)
    .moveTo(PW / 2, 0)
    .lineTo(PW / 2, MY)
    .threePointArc((MX + K, MY + K), (MX, PH))
    .lineTo(-MX, PH)
    .threePointArc((-MX - K, MY + K), (-PW / 2, MY))
    .lineTo(-PW / 2, 0)
    .close()
    .extrude(PT)
)

# flat arm + ring, lying on the bed
arm = (
    cq.Workplane("XY")
    .moveTo(-AH, 4.0)
    .lineTo(AH, 4.0)
    .lineTo(AH, Y1)
    .threePointArc((0.0, RCY - AR), (-AH, Y1))
    .close()
    .extrude(T)
)
ring = cq.Workplane("XY").center(0, RCY).circle(ROR).circle(RIR).extrude(T)

# vertical-plane wedge that tapers the arm from tall at the plate to 8 mm at the ring
wplane = cq.Plane(origin=(-30, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
wedge = (
    cq.Workplane(wplane)
    .moveTo(0, 0)
    .lineTo(0, 22)
    .lineTo(36, 8)
    .lineTo(140, 8)
    .lineTo(140, 0)
    .close()
    .extrude(60)
)

body = arm.union(ring).intersect(wedge).union(plate)

# two countersunk mounting holes through the plate
for z in (30.0, 50.0):
    cs = (
        cq.Workplane(front)
        .center(0, z)
        .circle(5.0)
        .workplane(offset=2.5)
        .circle(2.6)
        .loft()
    )
    thru = cq.Workplane(front).center(0, z).circle(2.6).extrude(9.0)
    body = body.cut(cs.union(thru))

result = body