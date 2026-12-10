import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
L, W = 110.0, 75.0          # oval footprint
H = 20.0                    # overall height (incl. feet)
WALL = 3.0
FOOT_H = 4.0
FOOT_R = 6.0
FOOT_POS = (33.0, 20.0)     # four feet, one per quadrant
DROP = 5.0                  # floor fall
FLOOR_T_LOW = 4.0           # floor thickness above base plane at low end
SLOT_W = 5.0                # drainage slot width
SLOT_L = 7.0                # drainage slot length (radial)
SLOT_INSET = 2.0            # gap between slot start and inner wall
SLOT_ANGLES = (150.0, 162.0, 174.0, 186.0, 198.0, 210.0)  # ellipse params, low end = 180 deg

a_out, b_out = L / 2.0, W / 2.0
a_in, b_in = a_out - WALL, b_out - WALL
z_base = FOOT_H
z_low = z_base + FLOOR_T_LOW
z_high = z_low + DROP
z_mid = 0.5 * (z_low + z_high)
slope = DROP / (2.0 * a_in)

# ---------------- dish body ----------------
body = (cq.Workplane("XY").workplane(offset=z_base)
        .ellipse(a_out, b_out).extrude(H - z_base))
body = body.faces("<Z").edges().fillet(0.001)

# ---------------- feet ----------------
pts = [(sx * FOOT_POS[0], sy * FOOT_POS[1]) for sx in (-1, 1) for sy in (-1, 1)]
feet = cq.Workplane("XY").pushPoints(pts).circle(FOOT_R).extrude(FOOT_H + 0.2)
part = body.union(feet)

# ---------------- inner cavity with sloped floor ----------------
inner = (cq.Workplane("XY").workplane(offset=z_base)
         .ellipse(a_in, b_in).extrude(40.0))

xd = cq.Vector(1, 0, slope).normalized()
nrm = cq.Vector(-slope, 0, 1).normalized()
pl = cq.Plane(origin=cq.Vector(0, 0, z_mid), xDir=xd, normal=nrm)
cav = cq.Workplane(pl).ellipse(a_in + 10, b_in + 10).extrude(45.0).intersect(inner)
part = part.cut(cav)

# ---------------- six drainage slots near the low edge ----------------
slots = None
for tdeg in SLOT_ANGLES:
    t = math.radians(tdeg)
    px, py = a_in * math.cos(t), b_in * math.sin(t)
    ox, oy = math.cos(t) / a_in, math.sin(t) / b_in
    m = math.hypot(ox, oy)
    ix, iy = -ox / m, -oy / m          # inward normal
    o = cq.Vector(px + SLOT_INSET * ix, py + SLOT_INSET * iy, 0.0)
    spl = cq.Plane(origin=o, xDir=cq.Vector(ix, iy, 0.0), normal=cq.Vector(0, 0, 1))
    s = (cq.Workplane(spl).center(SLOT_L / 2.0, 0)
         .rect(SLOT_L, SLOT_W).extrude(30.0))
    slots = s if slots is None else slots.union(s)

slots = slots.intersect(inner)         # never touch the 3 mm walls
part = part.cut(slots)

result = part