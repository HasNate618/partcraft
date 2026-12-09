import cadquery as cq

# ---------- parameters (mm) ----------
BASE_L = 132.0      # X: across the boards
BASE_D = 106.0      # Y: front-to-back
BASE_H = 12.0
CORNER_R = 9.0

FIN_T = 8.0         # divider thickness
FIN_D = 96.0        # divider length front-to-back
FIN_H = 76.0        # divider height above the base
TOP_INSET = 15.0    # slope of the divider top
COVE_R = 3.0        # cove fillet where dividers meet the base

SLOT_W = 20.0       # clear gap for a board
N_SLOTS = 4

PITCH = FIN_T + SLOT_W
N_FINS = N_SLOTS + 1
FIN_X = [(i - (N_FINS - 1) / 2.0) * PITCH for i in range(N_FINS)]
CHAN_X = [x + PITCH / 2.0 for x in FIN_X[:-1]]

# ---------- base plate ----------
base = cq.Workplane("XY").box(BASE_L, BASE_D, BASE_H, centered=(True, True, False))
base = base.edges("|Z").fillet(CORNER_R)

# ---------- dividers ----------
rack = base
for xc in FIN_X:
    fin = (
        cq.Workplane("YZ")
        .moveTo(-FIN_D / 2.0, BASE_H)
        .lineTo(FIN_D / 2.0, BASE_H)
        .lineTo(FIN_D / 2.0 - TOP_INSET, BASE_H + FIN_H)
        .lineTo(-FIN_D / 2.0 + TOP_INSET, BASE_H + FIN_H)
        .close()
        .extrude(FIN_T)
    )
    fin = fin.edges(
        cq.selectors.BoxSelector(
            (-1.0, -FIN_D / 2.0 - 1.0, BASE_H - 0.5),
            (FIN_T + 1.0, FIN_D / 2.0 + 1.0, BASE_H + 0.5),
        )
    ).fillet(COVE_R)
    fin = fin.translate((xc - FIN_T / 2.0, 0.0, 0.0))
    rack = rack.union(fin)

# ---------- drainage slots in each channel floor ----------
for xc in CHAN_X:
    drain = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .slot2D(70.0, 8.0)
        .extrude(BASE_H + 2.0)
        .rotate((0, 0, 0), (0, 0, 1), 90.0)
        .translate((xc, 0.0, 0.0))
    )
    rack = rack.cut(drain)

result = rack