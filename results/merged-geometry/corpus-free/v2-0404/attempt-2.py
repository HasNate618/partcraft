import cadquery as cq
import math

# ---------------- parameters (mm / deg) ----------------
ANG    = 20.0     # board tilt from horizontal
W      = 240.0    # board width (X)
S      = 200.0    # board length along the slope
T      = 6.0      # board plate thickness
Z0     = 12.0     # height of the board's low edge above the table
LIP_H  = 14.0     # ledge height (perpendicular to the board)
LIP_D  = 11.0     # ledge depth (along the slope)
SIDE_H = 6.0      # side rail height
SIDE_W = 8.0      # side rail width
WALL   = 4.0      # shell wall thickness
SKIN   = 5.0      # board plate thickness after hollowing

a  = math.radians(ANG)
ca = math.cos(a)
sa = math.sin(a)

# board frame (yb along slope from the low edge, zb normal out of drawing face)
def bg(yb, zb):
    return (yb * ca - zb * sa, yb * sa + zb * ca + Z0)

# ---------------- tilted board, ledge, side rails ----------------
board = cq.Workplane("XY").box(W, S, T).translate((0, S / 2, -T / 2))
ledge = cq.Workplane("XY").box(W, LIP_D, LIP_H).translate((0, LIP_D / 2, LIP_H / 2))
rails = (cq.Workplane("XY")
         .box(SIDE_W, S, SIDE_H).translate((-(W / 2 - SIDE_W / 2), S / 2, SIDE_H / 2))
         .union(cq.Workplane("XY").box(SIDE_W, S, SIDE_H)
                .translate((W / 2 - SIDE_W / 2, S / 2, SIDE_H / 2))))
board_part = board.union(ledge).union(rails).rotate((0, 0, 0), (1, 0, 0), ANG)

# ---------------- support body ----------------
fy, fz = bg(0, 0)                     # board surface at the low edge
by, bz = bg(S, 0)                     # board surface at the high edge

outer = (cq.Workplane("YZ")
         .polyline([(fy, 0), (fy, fz), (by, bz), (by, 0)]).close()
         .extrude(W / 2, both=True))

# hollow it out from underneath, leaving walls and a board skin
ceil_f = bg(0, -SKIN)[1]
ceil_b = bg(S, -SKIN)[1]
pocket = (cq.Workplane("YZ")
          .polyline([(fy + WALL, -25), (by - WALL, -25), (by - WALL, ceil_b),
                     (fy + WALL, ceil_f)]).close()
          .extrude(W / 2 - WALL, both=True))
shell = outer.cut(pocket)

# vertical stiffening ribs under the board
ribs = None
for x in (-84, -42, 0, 42, 84):
    r = (cq.Workplane("XY").box(4, 260, 140)
         .translate((x, 100, 60)).intersect(outer))
    ribs = r if ribs is None else ribs.union(r)
shell = shell.union(ribs)

result = shell.union(board_part)

# ---------------- soften edges ----------------
def safe_fillet(obj, sel, r):
    try:
        return obj.edges(sel).fillet(r)
    except Exception:
        return obj

result = safe_fillet(result, "|Y", 1.5)
result = safe_fillet(result, "|X", 1.0)