import cadquery as cq
import math

# ---- parameters -------------------------------------------------------------
H        = 110.0      # overall height
r_top    = 50.0       # 100 mm top diameter
r_base   = 37.5       # 75 mm base diameter
wall     = 3.0        # wall thickness (perpendicular to the tapered face)
base_t   = 5.0        # floor thickness
hole_d   = 5.0        # drain hole diameter
bc_r     = 20.0       # 40 mm bolt circle -> radius 20

# horizontal inset of the inner wall so the true wall thickness is 3 mm
slope    = math.atan((r_top - r_base) / H)
inset    = wall / math.cos(slope)

# ---- outer tapered shell ----------------------------------------------------
outer = (
    cq.Workplane("XY")
    .circle(r_base)
    .workplane(offset=H)
    .circle(r_top)
    .loft()
)

# ---- inner cavity (open top, 5 mm floor) -----------------------------------
r_in_bot = r_base + (r_top - r_base) * base_t / H - inset
r_in_top = r_top - inset

cavity = (
    cq.Workplane("XY")
    .workplane(offset=base_t)
    .circle(r_in_bot)
    .workplane(offset=H - base_t)
    .circle(r_in_top)
    .loft()
)

pot = outer.cut(cavity)

# ---- three drain holes on a 40 mm bolt circle ------------------------------
pts = [
    (bc_r * math.cos(math.radians(a)), bc_r * math.sin(math.radians(a)))
    for a in (0.0, 120.0, 240.0)
]

pot = pot.faces("<Z").workplane().pushPoints(pts).hole(hole_d)

result = pot