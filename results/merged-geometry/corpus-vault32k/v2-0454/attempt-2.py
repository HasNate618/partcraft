import cadquery as cq

# ---- parameters (mm) ----
W, D, H = 400.0, 250.0, 80.0     # overall envelope
PLATE_T = 5.0                    # top plate thickness
WALL_T = 6.0                     # side wall / divider thickness
CUBBY_W = 60.0                   # cubby width
CUBBY_H = 40.0                   # cubby height
SHELF_T = 5.0                    # shelf forming the cubby floors
FILLET = 3.0                     # edge fillets

BANK_W = 3.0 * CUBBY_W + 4.0 * WALL_T        # 204 storage bank
BANK_X0 = (W - BANK_W) / 2.0                 # 98  (centred)
CUBBY_TOP = H - PLATE_T                      # 75  cubby ceiling = underside of plate
CUBBY_BOT = CUBBY_TOP - CUBBY_H              # 35  cubby floor = shelf top
SHELF_BOT = CUBBY_BOT - SHELF_T              # 30  underside of shelf


def cut_box(x0, x1, z0, z1):
    """Box open in Y (extends past both faces) used as a cutting tool."""
    return (cq.Workplane("XY")
            .box(x1 - x0, D + 2.0, z1 - z0, centered=False)
            .translate((x0, -1.0, z0)))


# ---- outer shell: rounded vertical corners, rounded top rim ----
body = cq.Workplane("XY").rect(W, D).extrude(H)
body = body.edges("|Z").fillet(FILLET)
body = body.faces(">Z").edges().fillet(FILLET)

# ---- open bays at each end (under the plate, beside the storage bank) ----
body = body.cut(cut_box(WALL_T, BANK_X0, -1.0, CUBBY_TOP))
body = body.cut(cut_box(BANK_X0 + BANK_W, W - WALL_T, -1.0, CUBBY_TOP))

# ---- three cubbies + the cable channel under the shelf ----
x = BANK_X0 + WALL_T                          # 104
for _ in range(3):
    body = body.cut(cut_box(x, x + CUBBY_W, -1.0, SHELF_BOT))      # open space under shelf
    body = body.cut(cut_box(x, x + CUBBY_W, CUBBY_BOT, CUBBY_TOP)) # cubby
    x += CUBBY_W + WALL_T

result = body