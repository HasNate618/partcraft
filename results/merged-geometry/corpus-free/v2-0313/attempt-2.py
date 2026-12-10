import cadquery as cq

# ------------------------------------------------------------------
# Windowsill clip-on planter
# Reference geometry: sill top face = z 0, sill front (outer) face = y -8,
# sill thickness 24 mm (z -24 .. 0), sill extends toward +y (into the room).
# ------------------------------------------------------------------

PT    = 6.0     # pot wall thickness
FLOOR = 8.0     # pot floor thickness
H     = 80.0    # pot height
W0, D0 = 126.0, 86.0     # outer footprint at the bottom
W1, D1 = 146.0, 106.0    # outer footprint at the rim (tapered planter)

# --- tapered outer body --------------------------------------------
outer = (
    cq.Workplane("XY").rect(W0, D0)
    .workplane(offset=H).rect(W1, D1)
    .loft()
)

# --- tapered soil cavity (runs 3 mm proud of the rim to open the top)
inner = (
    cq.Workplane("XY").workplane(offset=FLOOR).rect(W0 - 2 * PT, D0 - 2 * PT)
    .workplane(offset=H + 3 - FLOOR).rect(W1 - 2 * PT, D1 - 2 * PT)
    .loft()
)

pot = outer.cut(inner)

# --- drainage holes in the floor -----------------------------------
for x in (-40.0, -20.0, 0.0, 20.0, 40.0):
    drill = cq.Solid.makeCylinder(
        4.0, FLOOR + 4.0,
        cq.Vector(x, 0, FLOOR + 1.0),
        cq.Vector(0, 0, -1),
    )
    pot = pot.cut(cq.Workplane("XY").add(drill))

# --- front apron that hangs over the sill edge ---------------------
leg = (
    cq.Workplane("XY")
    .box(W0, 8.0, 35.0)
    .translate((0.0, -39.0, -15.5))       # y -43..-35, z -33..+2
)

# --- return foot that grips under the sill -------------------------
foot = (
    cq.Workplane("XY")
    .box(W0, 49.0, 8.0)
    .translate((0.0, -18.5, -28.0))       # y -43..+6, z -32..-24
)

hook = leg.union(foot)

# soften the leading edge of the foot so it slides over the sill lip
hook = hook.edges(
    cq.selectors.BoxSelector(
        (-W0 / 2 - 1, -44, -33), (W0 / 2 + 1, -41, -30.5)
    )
).chamfer(2.0)

result = pot.union(hook)