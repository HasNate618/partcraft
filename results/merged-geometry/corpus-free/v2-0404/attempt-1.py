import cadquery as cq
import math

# ---------------- parameters ----------------
ANG = 20.0                      # board tilt from horizontal (deg)
W   = 350.0                     # board width  (X)
S   = 250.0                     # board length along the slope (Y, local)
T   = 7.0                       # board plate thickness
LIP_H = 16.0                    # height of bottom ledge (perpendicular to board)
LIP_D = 11.0                    # depth of ledge (along slope)
SIDE_H = 7.0                    # side rail height
SIDE_W = 9.0                    # side rail width
WALL = 5.0                      # shell wall thickness
SKIN = 6.5                      # board skin left by the under-pocket
Z0  = 12.0                      # board front edge height above the table

a = math.radians(ANG)
ca, sa = math.cos(a), math.sin(a)

# board frame (yb along slope, zb = normal out of drawing face) -> global (Y,Z)
def bg(yb, zb):
    return (yb * ca - zb * sa, yb * sa + zb * ca + Z0)

# ---------------- board + ledge + side rails ----------------
# built flat in a local XY frame, then tilted and lifted into place
board = cq.Workplane("XY").box(W, S, T).translate((0, S / 2.0, -T / 2.0))
lip   = cq.Workplane("XY").box(W, LIP_D, LIP_H).translate((0, LIP_D / 2.0, LIP_H / 2.0))
rails = (cq.Workplane("XY")
         .box(SIDE_W, S, SIDE_H).translate((-(W / 2.0 - SIDE_W / 2.0), S / 2.0, SIDE_H / 2.0))
         .union(cq.Workplane("XY").box(SIDE_W, S, SIDE_H)
                .translate((W / 2.0 - SIDE_W / 2.0, S / 2.0, SIDE_H / 2.0))))

board_part = board.union(lip).union(rails)
board_part = board_part.rotate((0, 0, 0), (1, 0, 0), ANG)

# ---------------- support body beneath the board ----------------
# outer profile in the YZ plane: flat base, vertical back, board underside on top
yb_back = S + LIP_D * 0.0
fy, fz = bg(0.0, 0.0)                 # front top edge  (board surface @ ledge)
by, bz = bg(S, 0.0)                   # back  top edge  (board surface @ rear)
uy, uz = bg(0.0, -T)                  # underside at front
byu, bzu = bg(S, -T)                  # underside at rear

pts = [
    (fy,    0.0),      # front bottom
    (fy,    fz),       # front face up to board edge
    (by,    bz),       # along the underside of the board to the rear
    (by,    0.0),      # down the vertical back face
]
support = (cq.Workplane("YZ").polyline(pts).close().extrude(W, both=True)
           .translate((-W / 2.0 + W / 2.0, 0, 0)))
support = (cq.Workplane("YZ").polyline(pts).close().extrude(W / 2.0, both=True))

# hollow the underside: pocket cut upward, leaving walls + board skin
ceil_f = (fy, fz - SKIN / ca)
ceil_b = (by, bz - SKIN / ca)
pk = [
    (fy + WALL, -20.0),
    (by - WALL, -20.0),
    (by - WALL, ceil_b[1]),
    (fy + WALL, ceil_f[1]),
]
pocket = (cq.Workplane("YZ").polyline(pk).close()
          .extrude(W / 2.0 - WALL, both=True))
support = support.cut(pocket)

result = support.union(board_part)

# ---------------- finish ----------------
result = result.edges("|Y").fillet(1.2)