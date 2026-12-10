import cadquery as cq
import math

H = 100.0          # overall height
R_BASE = 47.5      # outer radius at floor (95 dia)
R_BODY_TOP = 57.0  # outer radius at top of main taper
Z_STEP = 88.0      # start of 12 mm rim band
R_FLARE = 59.1
Z_FLARE = 90.0
R_TOP = 60.1       # outer radius at rim corner (fillet lands the max radius at 60.0 -> 120 dia)
FLOOR = 5.0        # floor thickness
R_IN_TOP = 55.0    # inner radius at rim top -> 5 mm rim wall
R_IN_BOT = 45.04   # inner radius at floor level
HOLE_R = 3.0       # drain hole radius (6 mm dia)
HOLE_PCD_R = 22.0  # drain hole bolt circle radius

# --- outer body: tapered cone with a 12 mm flared rim band at the top ---
outer = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(R_BASE, 0)
    .lineTo(R_BODY_TOP, Z_STEP)
    .lineTo(R_FLARE, Z_FLARE)
    .lineTo(R_TOP, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

# --- inner cavity: straight tapered cone, 3 mm wall -> 5 mm at the rim ---
cavity = (
    cq.Workplane("XZ")
    .moveTo(0, FLOOR)
    .lineTo(R_IN_BOT, FLOOR)
    .lineTo(R_IN_TOP, H)
    .lineTo(0, H)
    .close()
    .revolve(360, (0, 0, 0), (0, 1, 0))
)

pot = outer.cut(cavity)

# --- three 6 mm drain holes through the floor, on a 44 mm bolt circle ---
hole_pts = [
    (HOLE_PCD_R * math.cos(math.radians(a)), HOLE_PCD_R * math.sin(math.radians(a)))
    for a in (0.0, 120.0, 240.0)
]
holes = (
    cq.Workplane("XY", origin=(0, 0, -1.0))
    .pushPoints(hole_pts)
    .circle(HOLE_R)
    .extrude(FLOOR + 2.0)
)
pot = pot.cut(holes)

# --- 1 mm rounded edge on the top rim (outer and inner lips) ---
top_sel = cq.selectors.BoxSelector((-70, -70, H - 0.5), (70, 70, H + 0.5))
pot = pot.edges(top_sel).fillet(1.0)

result = pot