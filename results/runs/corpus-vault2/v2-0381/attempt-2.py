import cadquery as cq

# ---- parameters (mm) ----
L = 350.0        # overall length  (X)
W = 70.0         # overall width   (Y)
H = 45.0         # overall height  (Z)
T = 2.0          # wall / floor / divider thickness
R_END = 30.0     # corner radius at both ends
PITCH = 80.0     # divider centre-to-centre spacing
N_DIV = 4        # four dividers -> five slots

# ---- outer shell: rounded-corner box, hollowed from the open top ----
body = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(H)
    .edges("|Z")
    .fillet(R_END)         # round the two ends (10 mm flat left in the middle)
    .faces(">Z")
    .shell(-T)             # 2 mm walls + 2 mm floor, open top
)

# ---- dividers: 2 mm plates on an 80 mm pitch, centred in the tray ----
xs = [(i - (N_DIV - 1) / 2.0) * PITCH for i in range(N_DIV)]
dividers = (
    cq.Workplane("XY")
    .pushPoints([(x, 0.0) for x in xs])
    .rect(T, W - 2.0)      # runs 1 mm into each side wall so it fuses
    .extrude(H)            # floor to rim, flush with the top
)

result = body.union(dividers)