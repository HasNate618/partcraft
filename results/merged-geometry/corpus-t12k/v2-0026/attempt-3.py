import cadquery as cq

# ---------------------------------------------------------------- parameters (mm)
BOARD_T = 18.0    # cutting-board thickness this clip is sized for
CLEAR   = 0.20    # side clearance board -> clip wall
WALL_T  = 2.4     # vertical wall thickness
PAD_T   = 5.0     # base pad thickness (board is held this far off the counter)
PAD_IN  = 30.0    # how far the pad reaches in under the board
CAP_IN  = 9.0     # how far the top cap reaches in over the board
CAP_T   = 1.8     # top cap thickness
FIT     = 0.10    # interference on the board's top face (keeps the clip on the board)
ZTOP    = BOARD_T + CAP_T

XI = CLEAR              #  0.20 inner face of the walls
XO = CLEAR - WALL_T     # -2.20 outer face of the walls

# ---------------------------------------------------------------- base pad
pad = (cq.Workplane("XY")
       .box(PAD_IN - XO, PAD_IN - XO, PAD_T, centered=False)
       .translate((XO, XO, -PAD_T)))

# ---------------------------------------------------------------- two vertical walls (outside the board corner)
wall_x = (cq.Workplane("XY")
          .box(XI - XO, PAD_IN - XO, ZTOP + PAD_T, centered=False)
          .translate((XO, XO, -PAD_T)))
wall_y = (cq.Workplane("XY")
          .box(PAD_IN - XO, XI - XO, ZTOP + PAD_T, centered=False)
          .translate((XO, XO, -PAD_T)))

# ---------------------------------------------------------------- top cap that traps the board corner
cap = (cq.Workplane("XY")
       .box(CAP_IN - XO, CAP_IN - XO, CAP_T, centered=False)
       .translate((XO, XO, BOARD_T - FIT)))

clip = pad.union(wall_x).union(wall_y).union(cap)

# ---------------------------------------------------------------- rounded outer corner
clip = (clip
        .edges(cq.selectors.BoxSelector((XO - 0.5, XO - 0.5, -PAD_T - 1),
                                        (XO + 0.5, XO + 0.5, ZTOP + 1)))
        .fillet(5.0))

# ---------------------------------------------------------------- counter-side grip: shallow sealed cavity + deep cups
grip = (cq.Workplane("XY")
        .box(25.0, 25.0, 0.8, centered=False)
        .translate((1.0, 1.0, -PAD_T)))

for cx, cy in [(8.0, 8.0), (8.0, 20.0), (20.0, 8.0), (20.0, 20.0)]:
    cup = (cq.Workplane("XY").circle(4.5).extrude(2.4)).translate((cx, cy, -PAD_T))
    grip = grip.union(cup)

clip = clip.cut(grip)

result = clip