import cadquery as cq

# ---------- dimensions ----------
# square frame tube: 20 x 20 mm (socket 20.4)
# round tube: 22 mm OD (socket 22.4)

# base block with square frame socket
body = cq.Workplane("XY").box(36, 34, 27, centered=(True, True, False))

# round-tube clamp collar, axis along Y, centred at z = 39
collar = (
    cq.Workplane("XZ")
    .center(0, 39)
    .circle(15.5)          # 30 mm OD
    .extrude(15, both=True) # 30 mm long along Y
)
body = body.union(collar)

# clamp bolt lugs on +X side
upper_lug = (
    cq.Workplane("XY")
    .box(19, 16, 9, centered=(False, True, False))
    .translate((12, 0, 40.6))
)
lower_lug = (
    cq.Workplane("XY")
    .box(19, 16, 9, centered=(False, True, False))
    .translate((12, 0, 28.4))
)
body = body.union(upper_lug).union(lower_lug)

# round tube bore, along Y
round_bore = (
    cq.Workplane("XZ")
    .center(0, 39)
    .circle(11.2)
    .extrude(17, both=True)
)
body = body.cut(round_bore)

# square frame socket, along X
square_socket = (
    cq.Workplane("XY")
    .box(38, 20.4, 20.4)
    .translate((0, 0, 13.5))
)
body = body.cut(square_socket)

# radial clamp slit on +X side
slit = (
    cq.Workplane("XY")
    .box(30, 32, 3.2, centered=(False, True, False))
    .translate((5, 0, 37.4))
)
body = body.cut(slit)

# M5 clamp bolt clearance hole
bolt_hole = (
    cq.Workplane("XY")
    .center(23, 0)
    .circle(2.75)
    .extrude(27)
    .translate((0, 0, 25))
)
body = body.cut(bolt_hole)

# M5 hex nut trap in the underside of the lower lug
nut_trap = (
    cq.Workplane("XY")
    .center(23, 0)
    .polygon(6, 9.4)
    .extrude(5.5)
    .translate((0, 0, 28.4))
)
body = body.cut(nut_trap)

# two M4 grub-screw pilots for the square frame socket
for xs in (-9, 9):
    set_hole = (
        cq.Workplane("XZ")
        .center(xs, 13.5)
        .circle(1.8)
        .extrude(8)
        .translate((0, 17, 0))
    )
    body = body.cut(set_hole)

result = body