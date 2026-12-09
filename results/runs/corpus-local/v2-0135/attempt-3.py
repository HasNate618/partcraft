import cadquery as cq

# ---------------------------------------------------------------- dimensions
L       = 230.0   # overall width  (across both shoes of a pair)
D       = 120.0   # overall depth  (heel at back, toe at front)
H       = 38.0    # wall height at the back   -> heel cup
FRONT_H = 12.0    # wall height at the front  -> low toe lip
BASE_T  = 5.0     # floor thickness
WALL_T  = 8.0     # side wall / divider thickness
TOP_MID = 29.0    # height of the curved top edge at mid depth

# ---------------------------------------------------------------- wall profile
def wall_solid():
    return (
        cq.Workplane("YZ")
        .moveTo(0, 0)
        .lineTo(D, 0)
        .lineTo(D, H)
        .threePointArc((D * 0.5, TOP_MID), (0.0, FRONT_H))
        .close()
        .extrude(WALL_T)
    )

# ---------------------------------------------------------------- base + walls
base  = cq.Workplane("XY").box(L, D, BASE_T, centered=(False, False, False))
w     = wall_solid()
left  = w.translate((0.0, 0.0, 0.0))
mid   = w.translate(((L - WALL_T) / 2.0, 0.0, 0.0))
right = w.translate((L - WALL_T, 0.0, 0.0))

part = base.union(left).union(mid).union(right)

# ---------------------------------------------------------------- soften all vertical edges (outer corners + divider ends)
part = part.edges("|Z").fillet(3.5)

# ---------------------------------------------------------------- round the curved wall tops
part = part.faces(">Z").edges().fillet(1.5)

# ---------------------------------------------------------------- drainage slots in the floor
chan = (L - 3.0 * WALL_T) / 2.0          # 103 mm clear channel width
cL   = WALL_T + chan / 2.0               # left  channel centre x
cR   = 2.0 * WALL_T + chan + chan / 2.0  # right channel centre x
xs   = [c + o for c in (cL, cR) for o in (-36.0, -12.0, 12.0, 36.0)]

part = part.cut(
    cq.Workplane("XY").pushPoints([(x, 65.0) for x in xs]).rect(6.0, 60.0).extrude(12.0)
)

# ---------------------------------------------------------------- shallow pads under the four corners
feet = [(22.0, 22.0), (L - 22.0, 22.0), (22.0, D - 22.0), (L - 22.0, D - 22.0)]
part = part.cut(cq.Workplane("XY").pushPoints(feet).circle(9.0).extrude(1.6))

result = part