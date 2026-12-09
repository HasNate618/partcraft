import cadquery as cq

# ---- overall envelope -------------------------------------------------
L = 350.0          # length  (X)
W = 70.0           # width   (Y)
H = 45.0           # height  (Z)
t = 2.0            # wall / floor / divider thickness
R = 30.0           # plan-view corner (end) radius

# ---- outer body -------------------------------------------------------
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R)
)

# ---- open-top cavity (2 mm walls + 2 mm floor) ------------------------
cavity = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)
    .edges("|Z")
    .fillet(R - t)
)

tray = body.cut(cavity)

# ---- four 2 mm dividers at 80 mm pitch, full height ------------------
# inner cavity spans -173..+173; divider centres at -120,-40,40,120
# -> slots: 52 | 78 | 78 | 78 | 52  (2 mm dividers, 80 mm centre pitch)
for x in (-120.0, -40.0, 40.0, 120.0):
    d = (
        cq.Workplane("XY")
        .workplane(offset=t / 2)
        .center(x, 0)
        .rect(t, W)
        .extrude(H - t / 2)
    )
    tray = tray.union(d)

result = tray