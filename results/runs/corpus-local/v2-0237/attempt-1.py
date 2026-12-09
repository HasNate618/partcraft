import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
H = 130.0                       # overall height
W0, D0, R0 = 96.0, 56.0, 18.0   # bottom width / depth / front corner radius
W1, D1, R1 = 148.0, 74.0, 26.0  # top width / depth / front corner radius
T = 3.2                         # side + front wall thickness
TB = 8.0                        # back wall (mounting plate) thickness
FLOOR = 6.0                     # floor thickness
S = math.sqrt(0.5)


def dims(z):
    f = z / H
    return (W0 + (W1 - W0) * f,
            D0 + (D1 - D0) * f,
            R0 + (R1 - R0) * f)


def dprof(z, W, D, r, y0=0.0):
    """D shaped closed wire: flat back at y=y0, width W, depth D, front corners radius r."""
    hw = W / 2.0
    yf = y0 + D
    c = r * S
    wp = (cq.Workplane("XY").workplane(offset=z)
          .moveTo(-hw, y0)
          .lineTo(hw, y0)
          .lineTo(hw, yf - r)
          .threePointArc((hw - r + c, yf - r + c), (hw - r, yf))
          .lineTo(-hw + r, yf)
          .threePointArc((-hw + r - c, yf - r + c), (-hw, yf - r))
          .close())
    return wp.wires().val()


# ---------------- outer body ----------------
outer = cq.Solid.makeLoft([dprof(0.0, W0, D0, R0),
                           dprof(H, W1, D1, R1)], ruled=True)

# ---------------- inner cavity ----------------
z_top = H + 3.0
wb, db, rb = dims(FLOOR)
wt, dt, rt = dims(z_top)
cav_bot = dprof(FLOOR, wb - 2 * T, db - T - TB, max(rb - T, 3.0), y0=TB)
cav_top = dprof(z_top, wt - 2 * T, dt - T - TB, max(rt - T, 3.0), y0=TB)
cavity = cq.Solid.makeLoft([cav_bot, cav_top], ruled=True)

body = outer.cut(cavity)

# ---------------- lowered / scooped front rim ----------------
# cylinder (axis along X) centred at y=130, z=164.9, r=105.9
# -> passes through the front rim at (y=74, z=75) and starts cutting at the
#    side rim around y=30, leaving the back rim at full height
scoop = cq.Solid.makeCylinder(105.9, 260.0,
                              cq.Vector(-130.0, 130.0, 164.9),
                              cq.Vector(1, 0, 0))
body = body.cut(scoop)

# ---------------- keyhole mounting slots in the back plate ----------------
for x0 in (-34.0, 34.0):
    hole = cq.Solid.makeCylinder(4.0, 12.0, cq.Vector(x0, -1.0, 112.0), cq.Vector(0, 1, 0))
    slot = cq.Solid.makeBox(4.0, 12.0, 10.0, cq.Vector(x0 - 2.0, -1.0, 102.0))
    round_bot = cq.Solid.makeCylinder(2.0, 12.0, cq.Vector(x0, -1.0, 102.0), cq.Vector(0, 1, 0))
    body = body.cut(hole.fuse(slot).fuse(round_bot))

# ---------------- drainage holes in the floor ----------------
for (dx, dy) in ((0.0, 40.0), (-28.0, 30.0), (28.0, 30.0)):
    body = body.cut(cq.Solid.makeCylinder(2.75, 20.0,
                                         cq.Vector(dx, dy, -6.0),
                                         cq.Vector(0, 0, 1)))

result = body