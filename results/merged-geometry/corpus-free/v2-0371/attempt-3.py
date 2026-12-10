import cadquery as cq

# ---------------- key dimensions (mm) ----------------
H_CONE      = 55.0     # conical body height
H_SPOUT     = 30.0     # straight spout length below the cone
R_TOP_OUT   = 35.0     # 70 mm top diameter
R_TOP_IN    = 33.0     # 2 mm wall at the rim
R_SPOUT     = 5.0      # 10 mm spout outer diameter
R_BORE      = 4.0      # 8 mm hollow bore running right through

Z_MATE = H_SPOUT                # cone / spout junction
Z_TOP  = H_SPOUT + H_CONE       # funnel rim height (85 mm overall)

# ---------------- revolved body ----------------
# outer: spout cylinder + cone 70 -> 10 ; inner: 8 mm bore + inner cone 8 -> 66
profile = [
    (R_BORE,      0.0),         # bottom of bore
    (R_SPOUT,     0.0),         # bottom of spout wall
    (R_SPOUT,     Z_MATE),      # spout up to cone junction
    (R_TOP_OUT,   Z_TOP),       # cone outer, 70 mm rim
    (R_TOP_IN,    Z_TOP),       # 2 mm rim wall
    (R_BORE,      Z_MATE),      # inner cone down to the 8 mm bore
]

funnel = (
    cq.Workplane("XZ")
    .polyline(profile)
    .close()
    .revolve(360.0, (0.0, 0.0), (0.0, 1.0))
)

# ---------------- air vent groove inside the spout ----------------
# shallow groove in the bore wall: full spout length, dies out where the cone opens
G_DEPTH = 0.3          # cut into the 1 mm spout wall -> 0.7 mm of wall left
G_WIDTH = 2.4          # tangential width, keeps ~0.7 mm2 vent section
X_IN    = 3.0                      # starts well inside the void (no sliver)
X_OUT   = R_BORE + G_DEPTH         # 4.4 -> leaves 0.6 mm of spout wall
X_CENT  = (X_IN + X_OUT) / 2.0
X_WIDTH = X_OUT - X_IN

groove = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .center(X_CENT, 0.0)
    .box(X_WIDTH, G_WIDTH, Z_TOP, centered=(True, True, False))
)

result = funnel.cut(groove).clean()

# nice to have for downstream use
result = result.val().isValid() and result or result