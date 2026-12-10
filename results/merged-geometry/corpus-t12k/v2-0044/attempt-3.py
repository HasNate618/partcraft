import cadquery as cq
import math

W, H, T = 100.0, 50.0, 4.0
WALL = 4.0

# ---------- backplate: 100 wide x 50 tall x 4 thick, rounded corners ----------
plate = (
    cq.Workplane("XY")
    .moveTo(-45.0, -25.0)
    .lineTo(45.0, -25.0)
    .threePointArc((48.53553, -23.53553), (50.0, -20.0))
    .lineTo(50.0, 20.0)
    .threePointArc((48.53553, 23.53553), (45.0, 25.0))
    .lineTo(-45.0, 25.0)
    .threePointArc((-48.53553, 23.53553), (-50.0, 20.0))
    .lineTo(-50.0, -20.0)
    .threePointArc((-48.53553, -23.53553), (-45.0, -25.0))
    .close()
    .extrude(T)                                  # x -50..50, y -25..25, z 0..4
    .rotate((0, 0, 0), (1, 0, 0), -90)           # -> y 0..4, z -25..25
    .translate((0.0, 0.0, H / 2.0))              # -> y 0..4, z 0..50
)

# ---------- hooks: 25 mm forward of the plate face ----------
BEND = 10.0           # outer bend radius
ARM = 6.0             # arm thickness (in Z)
Z0 = 6.0              # underside of the arm
HW = 10.0             # hook width in X
YC = 19.0             # bend centre Y -> tip reaches Y = 29 = 25 mm proud of face
ZC = Z0 + BEND        # 16.0
R_IN = BEND - ARM     # 4.0
S45 = math.sin(math.pi / 4)
C45 = math.cos(math.pi / 4)
A225 = math.radians(22.5)


def make_hook():
    start = (1.0, Z0)                                        # buried in the plate
    b = (YC, Z0)                                             # tangent start of bend
    m_out = (YC + BEND * math.cos(A225), ZC - BEND * math.sin(A225))
    c = (YC + BEND * C45, ZC + BEND * S45)                   # tip, outer corner
    k = (YC + 7.0 * C45, ZC + 7.0 * S45)                     # tip cap centre
    cap_mid = (k[0] - 3.0 * S45, k[1] + 3.0 * C45)           # cap bulge
    d = (YC + R_IN * C45, ZC + R_IN * S45)                   # tip, inner corner
    m_in = (YC + R_IN * math.cos(A225), ZC - R_IN * math.sin(A225))
    e = (YC, ZC - R_IN)                                      # tangent end of inner arc
    top = (1.0, Z0 + ARM)

    return (
        cq.Workplane("YZ")
        .moveTo(*start)
        .lineTo(*b)
        .threePointArc(m_out, c)
        .threePointArc(cap_mid, d)
        .threePointArc(m_in, e)
        .lineTo(*top)
        .close()
        .extrude(HW)
        .translate((-HW / 2.0, 0.0, 0.0))
    )


hooks = [make_hook().translate((x, 0.0, 0.0)) for x in (-32.0, 0.0, 32.0)]

# ---------- tray: 15 mm deep shelf above the hooks, 4 mm walls ----------
FLOOR_Z = 28.0
LIP = 10.0
DEPTH = 15.0
FY0, FY1 = 2.0, T + DEPTH           # 2 .. 19 (2 mm buried in the plate)
FCY, FD = (FY0 + FY1) / 2.0, FY1 - FY0
WTOP = FLOOR_Z + WALL + LIP / 2.0

tray = [
    cq.Workplane("XY").box(W, FD, WALL).translate((0.0, FCY, FLOOR_Z + WALL / 2.0)),
    cq.Workplane("XY").box(WALL, FD, LIP).translate((-(W - WALL) / 2.0, FCY, WTOP)),
    cq.Workplane("XY").box(WALL, FD, LIP).translate(((W - WALL) / 2.0, FCY, WTOP)),
    cq.Workplane("XY").box(W, WALL, LIP).translate((0.0, FY1 - WALL / 2.0, WTOP)),
]

# ---------- assembly ----------
result = plate
for h in hooks:
    result = result.union(h)
for p in tray:
    result = result.union(p)

# ---------- two 4 mm mounting holes ----------
for x in (-40.0, 40.0):
    bore = cq.Workplane("XY").add(
        cq.Solid.makeCylinder(2.0, 30.0, cq.Vector(x, -10.0, 45.0), cq.Vector(0, 1, 0))
    )
    result = result.cut(bore)