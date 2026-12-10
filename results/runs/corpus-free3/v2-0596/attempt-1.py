import cadquery as cq

L, W, H = 220.0, 150.0, 130.0
T = 3.0
BASE_T = 4.0
CR = 20.0
PLATE_T = 18.0
PLATE_H = 212.0
DIV_H = 115.0
DIV_T = 3.0
DIV_X = 55.0

# ---------- outer shell -------------------------------------------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z").fillet(CR)
)
outer = outer.edges(">Z").chamfer(1.5)

cavity = (
    cq.Workplane("XY").workplane(offset=BASE_T)
    .rect(L - 2 * T, W - 2 * T)
    .extrude(H + 20)
    .edges("|Z").fillet(CR - T)
)
body = outer.cut(cavity)

# ---------- centre handle / divider plate ------------------------------
plate = (
    cq.Workplane("YZ").workplane(offset=-PLATE_T / 2)
    .center(0, PLATE_H / 2)
    .rect(W - 1.0, PLATE_H)
    .vertices(">Z").fillet(25.0)
    .extrude(PLATE_T)
)
grip = (
    cq.Workplane("YZ").workplane(offset=-PLATE_T)
    .center(0, 172.0)
    .rect(80.0, 36.0)
    .vertices().fillet(17.5)
    .extrude(2 * PLATE_T)
)
plate = plate.cut(grip)

# ---------- compartment dividers --------------------------------------
def divider(x):
    return (
        cq.Workplane("XY")
        .box(DIV_T, W - 2.0, DIV_H, centered=(True, True, False))
        .translate((x, 0, 0))
    )

part = body.union(plate)
for x in (-DIV_X, DIV_X):
    part = part.union(divider(x))

# ---------- drain holes ------------------------------------------------
part = (
    part.faces("<Z").workplane()
    .pushPoints([(-80, 0), (-32, 0), (32, 0), (80, 0)])
    .hole(8.0)
)

result = part