import cadquery as cq

# ---------------------------------------------------------------
# Oven-handle tea towel bar
#   * clamp: 160 mm long (along the oven handle), 30 mm deep, 4 mm walls
#   * jaw: 22 mm pocket that hangs on the 20 mm oven handle
#   * 5 mm thumbscrew hole through the front wall
#   * rail: 6 mm dia, projecting 120 mm forward, 10 mm upturned end
# ---------------------------------------------------------------
L_CLAMP = 160.0      # length along the oven handle (X)
W_CLAMP = 30.0       # depth front-to-back (Y)
T = 4.0              # clamp body thickness
JAW = 22.0           # jaw width
RAIL_D = 6.0
PROJ = 120.0         # forward projection measured from the front face
UPTURN = 10.0

# ---- clamp body: C-section in the YZ plane, open downwards ----
body = (
    cq.Workplane("YZ")
    .moveTo(-W_CLAMP / 2, -14)
    .lineTo(-W_CLAMP / 2, 15)
    .lineTo(W_CLAMP / 2, 15)
    .lineTo(W_CLAMP / 2, -14)
    .lineTo(W_CLAMP / 2 - T, -14)
    .lineTo(W_CLAMP / 2 - T, 11)
    .lineTo(-(W_CLAMP / 2 - T), 11)
    .lineTo(-(W_CLAMP / 2 - T), -14)
    .close()
    .extrude(L_CLAMP, both=True)
)

# ---- 5 mm thumbscrew hole through the front wall (at x=0) ----
screw = (
    cq.Workplane(cq.Plane(origin=(0, 6, 0), xDir=(1, 0, 0), normal=(0, 1, 0)))
    .circle(2.5)
    .extrude(16)
)

# ---- towel rail: 6 mm rod, bent up 10 mm at the far end ----
z_axis = 8.0
r_bend = z_axis                 # 8 mm radius quarter bend
y_bend = 15 + PROJ - r_bend     # 127  (bend centre plane)
pipe_1 = cq.Solid.makeCylinder(RAIL_D / 2, y_bend - 15,
                               cq.Vector(0, 15, z_axis), cq.Vector(0, 1, 0))
pipe_2 = cq.Solid.makeCylinder(RAIL_D / 2, UPTURN - r_bend,
                               cq.Vector(0, 15 + PROJ, z_axis + r_bend),
                               cq.Vector(0, 0, 1))
# quarter torus bend: circle revolved 90 deg about the X axis through the bend centre
bend_profile = (
    cq.Workplane(cq.Plane(origin=(0, y_bend, z_axis), xDir=(1, 0, 0), normal=(0, -1, 0)))
    .circle(RAIL_D / 2)
)
bend = bend_profile.revolve(90,
                            axisStart=(0, y_bend, z_axis + r_bend),
                            axisEnd=(1, y_bend, z_axis + r_bend))
rail = cq.Workplane(obj=pipe_1).union(cq.Workplane(obj=pipe_2)).union(bend)

result = body.union(rail).cut(screw)