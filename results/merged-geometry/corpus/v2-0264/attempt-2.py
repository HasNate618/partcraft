import cadquery as cq

# --- parameters (mm) ---
L = 300.0        # overall length (X)
W = 70.0         # overall width / depth (Y)
H = 70.0         # body height (Z)
T = 3.0          # wall & floor thickness
BP = 30.0        # back plate height above the rim
NOTCH_W = 22.0   # hook notch width (fits a 20 mm rail with 1 mm clearance/side)
NOTCH_D = 12.0   # hook notch depth measured down from the plate top edge
DRAIN_D = 5.0    # drain hole diameter

# --- body: outer box + back plate, minus the planting cavity ---
body = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
back_plate = (
    cq.Workplane("XY")
    .box(L, T, BP, centered=(True, True, False))
    .translate((0.0, -W / 2 + T / 2, H))
)
outer = body.union(back_plate)

cavity = (
    cq.Workplane("XY")
    .box(L - 2 * T, W - 2 * T, H - T + 20.0, centered=(True, True, False))
    .translate((0.0, 0.0, T))
)
planter = outer.cut(cavity)

# --- upward-opening hook notch in the top of the back plate ---
notch = (
    cq.Workplane("XY")
    .box(NOTCH_W, T + 4.0, NOTCH_D, centered=(True, True, False))
    .translate((0.0, -W / 2 + T / 2, H + BP - NOTCH_D))
)
planter = planter.cut(notch)

# --- three 5 mm drain holes through the floor ---
drains = (
    cq.Workplane("XY", origin=(0.0, 0.0, -1.0))
    .pushPoints([(-75.0, 0.0), (0.0, 0.0), (75.0, 0.0)])
    .circle(DRAIN_D / 2)
    .extrude(T + 2.0)
)
planter = planter.cut(drains)

result = planter