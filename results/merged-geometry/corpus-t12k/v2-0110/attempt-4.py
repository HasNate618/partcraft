import cadquery as cq

# ---- parameters (mm) -------------------------------------------------------
W_IN    = 186.0                 # clear width across the sofa arm
T_SKIRT = 5.0
W_OUT   = W_IN + 2 * T_SKIRT    # 196 overall width
LEN     = 200.0                 # extent along the arm
H_SKIRT = 70.0                  # how far the cheeks drop down the arm sides
T_DECK  = 8.0
DECK_Z  = H_SKIRT + T_DECK      # 78  top surface of the deck

WELL_OD = 100.0
WELL_ID = 88.0
WELL_H  = 30.0

# ---- saddle body ----------------------------------------------------------
body = cq.Workplane("XY").box(W_OUT, LEN, DECK_Z, centered=(True, True, False))

# hollow out the underside so it straddles the arm (open at both ends)
body = body.cut(
    cq.Workplane("XY")
    .box(W_IN, LEN + 6, H_SKIRT + 1, centered=(True, True, False))
    .translate((0, 0, -0.5))
)

# ---- soften the saddle before the well goes on ----------------------------
body = body.edges("|Z and >X").fillet(3.0)     # outer corners, +X side
body = body.edges("|Z and <X").fillet(3.0)     # outer corners, -X side
body = body.faces("<Z").edges().chamfer(1.2)   # eased cheek bottoms

# ---- mug well on the deck -------------------------------------------------
body = body.union(
    cq.Workplane("XY").workplane(offset=DECK_Z).circle(WELL_OD / 2).extrude(WELL_H)
)
body = body.cut(
    cq.Workplane("XY").workplane(offset=DECK_Z).circle(WELL_ID / 2).extrude(WELL_H + 1)
)
body = body.faces(">Z").edges().fillet(2.5)    # rolled well rim

result = body