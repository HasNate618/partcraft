import cadquery as cq
import math

# ---- overall envelope -------------------------------------------------
W        = 50.0          # overall width  (X)
H        = 80.0          # overall height (Z)
ARM_T    = 4.0           # clamp arm / wall thickness
GAP      = 20.0          # sink-rim grip  (Y)
REACH    = 25.0          # clamp depth    (Z, arms below the bridge)
BR_T     = 4.0           # bridge thickness
CLAMP_D  = GAP + 2*ARM_T # 28 -> clamp outside depth in Y
Z_TOP    = REACH + BR_T  # 29 -> top of clamp bridge

CX, CY   = 0.0, 20.0     # brush-cup axis (back of cup tangent to y=0)
CUP_R    = 20.0          # cup OD 40
BORE_R   = 16.0          # cup ID 32   -> 4 mm wall
FLOOR_TOP= 50.0          # 30 mm deep cup (50 -> 80)
HOLE_R   = 4.0           # 8 mm drainage holes
HOLE_PCD = 9.0

# ---- C-clamp : slot 20 wide (Y) x 25 deep (Z), open downwards ---------
back_arm = (cq.Workplane("XY")
            .box(W, ARM_T, REACH, centered=(True, True, False))
            .translate((0, ARM_T/2, 0)))
front_arm = (cq.Workplane("XY")
             .box(W, ARM_T, REACH, centered=(True, True, False))
             .translate((0, GAP + 1.5*ARM_T, 0)))
bridge = (cq.Workplane("XY")
          .box(W, CLAMP_D, BR_T, centered=(True, True, False))
          .translate((0, CLAMP_D/2, REACH)))

# ---- tapered back riser (50 wide at clamp -> 24 wide at rim) ----------
w1 = cq.Workplane("XY", origin=(0, ARM_T/2, Z_TOP)).rect(W, ARM_T).wire().val()
w2 = cq.Workplane("XY", origin=(0, ARM_T/2, H)).rect(24.0, ARM_T).wire().val()
plate = cq.Solid.makeLoft([w1, w2], ruled=True)

# ---- conical pedestal under the cup (self supporting ~35 deg) ---------
cone = cq.Solid.makeCone(8.0, CUP_R, FLOOR_TOP - Z_TOP,
                         cq.Vector(CX, CY, Z_TOP), cq.Vector(0, 0, 1))

# ---- brush cup --------------------------------------------------------
cup = (cq.Workplane("XY").workplane(offset=FLOOR_TOP)
       .center(CX, CY).circle(CUP_R).extrude(H - FLOOR_TOP))

part = (back_arm.union(front_arm).union(bridge)
        .union(plate).union(cone).union(cup))

# ---- bore -------------------------------------------------------------
bore = (cq.Workplane("XY").workplane(offset=FLOOR_TOP)
        .center(CX, CY).circle(BORE_R).extrude(H - FLOOR_TOP + 2))
part = part.cut(bore)

# ---- drainage holes through the cup floor (exit under the cone flank) --
for a in (0.0, 120.0, 240.0):
    hx = CX + HOLE_PCD*math.sin(math.radians(a))
    hy = CY + HOLE_PCD*math.cos(math.radians(a))
    hole = (cq.Workplane("XY").workplane(offset=Z_TOP)
            .center(hx, hy).circle(HOLE_R)
            .extrude(FLOOR_TOP + 2 - Z_TOP))
    part = part.cut(hole)

result = part