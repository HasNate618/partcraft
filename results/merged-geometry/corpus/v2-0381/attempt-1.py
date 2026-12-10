import cadquery as cq

# ---------------- dimensions (mm) ----------------
L = 350.0          # overall length (X)
W = 70.0           # overall width  (Y)
H = 45.0           # overall height (Z)
T = 2.0            # wall / floor / divider thickness
R = 30.0           # rounded-end corner radius (plan view)

# four 2 mm dividers, 80 mm apart (centre to centre), symmetric about mid-length
DIV_X = [55.0, 135.0, 215.0, 295.0]

# ---------------- outer shell: 350 x 70 rounded rect, 45 tall ----------------
outer = (
    cq.Workplane("XY")
    .rect(L, W)
    .vertices()
    .fillet(R)
    .extrude(H)
)

# ---------------- open-top cavity, leaving a 2 mm floor ----------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=T)
    .rect(L - 2 * T, W - 2 * T)
    .vertices()
    .fillet(R - T)
    .extrude(H - T)
)

tray = outer.cut(cavity)

# ---------------- four dividers: 2 mm thick, floor to rim ----------------
for x in DIV_X:
    div = (
        cq.Workplane("XY")
        .box(T, W, H - T, centered=(True, True, False))  # full width -> fuses into both walls
        .translate((x, 0, T))
    )
    tray = tray.union(div)

result = tray.clean()