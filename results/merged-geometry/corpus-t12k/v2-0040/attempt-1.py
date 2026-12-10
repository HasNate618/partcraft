import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 90.0, 50.0, 25.0          # overall length, width, height
FOOT_H = 6.0                        # corner feet height
FOOT_D = 13.0                       # corner feet diameter
BASE_T = 4.0                        # base plate thickness (>= 3 mm wall)
WALL = 3.0                          # wall thickness
LIP_T = 8.0                         # front lip thickness (thicker grip lip)
LIP_ABOVE_FLOOR = 15.0              # raised front lip height above tray floor
SIDE_ABOVE_FLOOR = 10.0             # side / back wall height above tray floor
GAP_W = 8.0                         # drainage gap width
R_OUT, R_IN = 8.0, 5.0              # outer / inner vertical corner radii

FLOOR_Z = FOOT_H + BASE_T                  # 10  tray floor top
LIP_TOP = FLOOR_Z + LIP_ABOVE_FLOOR        # 25  front lip top (overall height)
SIDE_TOP = FLOOR_Z + SIDE_ABOVE_FLOOR      # 20  side/back wall top
Y_IN_FRONT = -W / 2 + LIP_T                # -17 inner face of front lip
Y_IN_BACK = W / 2 - WALL                   # 22  inner face of back wall
Y_MID = (Y_IN_FRONT + Y_IN_BACK) / 2       # 2.5
CAV_W = Y_IN_BACK - Y_IN_FRONT             # 39  cavity depth
CAV_L = L - 2 * WALL                       # 84  cavity length

# ---- 1. main body block ----
body = (
    cq.Workplane("XY")
    .box(L, W, H - FOOT_H, centered=(True, True, False))
    .translate((0, 0, FOOT_H))
    .edges("|Z").fillet(R_OUT)
)

# ---- 2. hollow out the tray ----
cavity = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR_Z)
    .center(0, Y_MID)
    .rect(CAV_L, CAV_W)
    .extrude(H - FLOOR_Z + 5)
    .edges("|Z").fillet(R_IN)
)
body = body.cut(cavity)

# ---- 3. lower the sides and back, keeping the raised front lip ----
upper_cut = cq.Workplane("XY").box(2 * L, 57, 20).translate((0, Y_IN_FRONT + 28.5, SIDE_TOP + 10))
body = body.cut(upper_cut)

# ---- 4. two 8 mm drainage gaps through the base ----
for sx in (-1, 1):
    slot = (
        cq.Workplane("XY")
        .box(GAP_W, CAV_W, BASE_T + 4)
        .translate((sx * 20.0, Y_MID, FOOT_H + BASE_T / 2))
    )
    body = body.cut(slot)

# ---- 5. four 6 mm corner feet ----
feet = (
    cq.Workplane("XY")
    .pushPoints([(-37, -17), (37, -17), (-37, 17), (37, 17)])
    .circle(FOOT_D / 2)
    .extrude(FOOT_H)
)
body = body.union(feet).clean()

result = body