import cadquery as cq

# ---------------- dimensions (mm) ----------------
plate_w  = 100.0      # back plate square
plate_t  = 5.0        # back plate thickness (along Y)
hole_d   = 5.5        # fixing holes
hole_c   = 40.0       # hole centres +/-40 => 10 mm from each edge

arm_len  = 60.0       # forward projection (along +Y)
arm_w    = 30.0       # arm width (X)
arm_t    = 6.0        # arm thickness (Z)

pin_d    = 15.0       # vertical pin diameter
pin_h    = 20.0       # pin height
pin_y    = arm_len - pin_d / 2.0   # pin flush with arm tip

# ---------------- back plate ----------------
# plate lies in the XZ plane, faces at y = 0 (wall side) and y = 5
result = (
    cq.Workplane("XY")
    .box(plate_w, plate_t, plate_w, centered=(True, False, True))
)

# ---------------- forward arm ----------------
# 30 wide in X, 6 thick in Z (centred on plate mid-height), from y=0 to y=60
arm = (
    cq.Workplane("XY")
    .box(arm_w, arm_len, arm_t, centered=(True, False, True))
)
result = result.union(arm)

# soften the two vertical root corners where the arm grows out of the plate
result = (
    result
    .edges(cq.selectors.BoxSelector((-16, 4, -3.5), (16, 6, 3.5)))
    .fillet(2.0)
)

# ---------------- vertical pin at arm tip ----------------
pin = (
    cq.Workplane("XY", origin=(0, pin_y, arm_t / 2.0))
    .circle(pin_d / 2.0)
    .extrude(pin_h)
)
result = result.union(pin)

# ---------------- four 5.5 mm fixing holes ----------------
holes = (
    cq.Workplane("XZ")
    .pushPoints([
        (hole_c,  hole_c),
        (-hole_c, hole_c),
        (hole_c, -hole_c),
        (-hole_c, -hole_c),
    ])
    .circle(hole_d / 2.0)
    .extrude(20.0, both=True)
)
result = result.cut(holes)

result = result.clean()