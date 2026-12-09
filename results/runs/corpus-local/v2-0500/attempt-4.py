import cadquery as cq

# ---------------------------------------------------------------
# "Flat" frame: panel lies in XZ, thickness along Y, book face at -Y
# (rider sits at -Y).  Whole part is tilted back 20 deg at the end.
# ---------------------------------------------------------------

# main book panel : x -100..100, y -6..0, z 0..175
panel = (
    cq.Workplane("XY")
    .box(200, 6, 175, centered=(True, True, False))
    .translate((0, -3, 0))
)

# mounting boss behind the panel : x -46..46, y 0..24, z -12..42
boss = (
    cq.Workplane("XY")
    .box(92, 24, 54, centered=(True, True, False))
    .translate((0, 12, -12))
)

# bottom book shelf / lip with 45-ish degree chamfer underneath
lip_profile = [(-6, 0), (-14, 0), (-24, 10), (-24, 16), (-6, 16)]
lip = (
    cq.Workplane("YZ", origin=(-100, 0, 0))
    .polyline(lip_profile)
    .close()
    .extrude(200)
)

body = panel.union(boss).union(lip)

# page-holding spring tabs (post on the outer edge + inward flap)
for s in (-1, 1):
    post = cq.Workplane("XY").box(6, 10, 16).translate((s * 97, -11, 88))
    flap = cq.Workplane("XY").box(28, 4, 16).translate((s * 80, -13, 88))
    body = body.union(post).union(flap)

# handlebar cradle: 30 mm tube -> r 15.3, axis along X at (y=18, z=15)
cradle = (
    cq.Workplane("YZ", origin=(-60, 0, 0))
    .center(18, 15)
    .circle(15.3)
    .extrude(120)
)
body = body.cut(cradle)

# zip-tie tabs hanging under the boss (two slots each: tie in one, out the other)
for s in (-1, 1):
    xc = s * 30
    tab = cq.Workplane("XY").box(28, 14, 18).translate((xc, 15, -17))
    body = body.union(tab)
    for dx in (-7.5, 7.5):
        slot = cq.Workplane("XY").box(6.5, 22, 3.6).translate((xc + dx, 15, -17))
        body = body.cut(slot)

# spine relief groove down the middle of the book face
body = body.cut(cq.Workplane("XY").box(26, 3, 150).translate((0, -4.5, 100)))

# chamfer the two top corners of the panel
for s in (-1, 1):
    ch = (
        cq.Workplane("XY")
        .box(200, 40, 30)
        .rotate((0, 0, 0), (0, 1, 0), s * 45)
        .translate((s * 110.6, 0, 155.6))
    )
    body = body.cut(ch)

# tilt the whole stand back 20 deg, put the handlebar axis at the origin
bar_y, bar_z = 18.0, 15.0
a = 20.0
body = body.rotate((0, 0, 0), (1, 0, 0), -a)
import math
ny = bar_y * math.cos(math.radians(a)) + bar_z * math.sin(math.radians(a))
nz = -bar_y * math.sin(math.radians(a)) + bar_z * math.cos(math.radians(a))
body = body.translate((-ny, -nz, 0))

# sit the part on the print bed
bb = body.val().BoundingBox()
body = body.translate((0, 0, -bb.zmin))

result = body.val()