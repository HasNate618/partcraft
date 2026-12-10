import cadquery as cq

PLATE_W, PLATE_H, PLATE_T = 120.0, 60.0, 5.0
HOOK_R = 2.5
HOOK_Z = 20.0
HOLE_D = 4.0

# --- plate: X -60..60, Y -2.5..2.5, Z 0..60 (front face at Y=+2.5) ---
plate = (
    cq.Workplane("XY")
    .box(PLATE_W, PLATE_T, PLATE_H)
    .translate((0, 0, PLATE_H / 2))
    .edges("|Y")
    .fillet(6.0)
)

# --- hook centreline: forward (+X) then up (+Z), quarter bend R8 ---
path = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(21.5, 0)
    .threePointArc((27.1569, 2.3431), (29.5, 8))
    .lineTo(29.5, 13)
)


def hook(xc):
    return (
        cq.Workplane("YZ")
        .circle(HOOK_R)
        .sweep(path)
        .rotate((0, 0, 0), (0, 0, 1), 90)
        .translate((xc, 0.5, HOOK_Z))
    )


part = plate.union(hook(-35.0)).union(hook(0.0)).union(hook(35.0))

holes = (
    cq.Workplane("XZ")
    .pushPoints([(-48.0, 50.0), (48.0, 50.0)])
    .circle(HOLE_D / 2)
    .extrude(20.0, both=True)
)

result = part.cut(holes).clean()