import cadquery as cq

# ------------------------------------------------------------------
# Controller display stand
#   - broad weighted base
#   - tall backrest leaning back 20 degrees
#   - front retaining lip
# Printed flat on its base, no supports required.
# ------------------------------------------------------------------

BASE_W = 170.0
BASE_D = 120.0
BASE_T = 7.0

# ---------------------------- base -------------------------------
base = (
    cq.Workplane("XY")
    .rect(BASE_W, BASE_D)
    .extrude(BASE_T)
    .edges("|Z")
    .fillet(15.0)
)

# -------------------------- backrest -----------------------------
# Make it as a rounded slab, then tilt it back 20 degrees.
back_h = 80.0
back_t = 8.0
back_w = 150.0

backrest = (
    cq.Workplane("XY")
    .box(back_w, back_t, back_h, centered=(True, True, True))
    .edges("|Z")
    .fillet(3.5)
    .rotate((0, 0, 0), (1, 0, 0), -20.0)
    .translate((0, 42.44, 43.22))
)

# soften the top long edges
backrest = backrest.faces(">Z").edges("|X").fillet(2.5)

# --------------------------- front lip ---------------------------
lip = (
    cq.Workplane("XY")
    .box(145.0, 8.0, 22.0, centered=(True, True, False))
    .edges("|Z")
    .fillet(3.5)
    .translate((0, -49.0, BASE_T))
)

lip = lip.faces(">Z").edges().fillet(2.5)

# ------------------- recesses for rubber feet --------------------
foot_recesses = (
    cq.Workplane("XY")
    .pushPoints([(-65.0, -40.0), (65.0, -40.0), (-65.0, 40.0), (65.0, 40.0)])
    .circle(6.0)
    .extrude(1.6)
)

# --------------------------- final part --------------------------
result = base.union(lip).union(backrest).cut(foot_recesses)

# clean out any tiny construction slivers
result = result.clean()