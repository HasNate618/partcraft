import cadquery as cq

# ---------------- dimensions (mm) ----------------
W      = 130.0            # overall width of the doorway (Y)
H      = 180.0            # overall height (Z)
T      = 12.0             # wall / jamb depth (X)
JAMB   = 20.0             # side jamb width
OPEN_W = W - 2*JAMB       # clear opening width  (90)
SPRING = 100.0            # spring line of the arch
R      = OPEN_W/2.0       # arch radius (45)
APEX   = SPRING + R       # top of the opening (145)

BASE_T = 5.0              # base plate thickness
BACK   = 22.0             # base behind the door
FRONT  = 95.0             # base under the books

# ---------------- door frame wall ----------------
frame = cq.Workplane("XY").box(T, W, H, centered=(False, True, False))
# round the top so the lintel reads like a capped wall and prints cleanly
frame = frame.faces(">Z").edges().fillet(4.0)

opening = (
    cq.Workplane("YZ")
    .moveTo(-OPEN_W/2, -2.0)
    .lineTo(-OPEN_W/2, SPRING)
    .threePointArc((0.0, APEX), (OPEN_W/2, SPRING))
    .lineTo(OPEN_W/2, -2.0)
    .close()
    .extrude(T + 4.0)
    .translate((-2.0, 0.0, 0.0))
)
frame = frame.cut(opening)

# ---------------- base plate ----------------
base = (
    cq.Workplane("XY")
    .box(BACK + FRONT, W, BASE_T, centered=(False, True, False))
    .translate((-BACK, 0.0, 0.0))
    .edges("|Z")
    .fillet(12.0)
)

# ---------------- stepped plinth behind the door ----------------
riser = (
    cq.Workplane("XY")
    .box(BACK, W - 24.0, 12.0, centered=(False, True, False))
    .translate((-BACK, 0.0, 0.0))
    .edges("|Z")
    .edges("<X")
    .fillet(6.0)
)

# ---------------- keystone at the crown ----------------
keystone = (
    cq.Workplane("YZ")
    .moveTo(-28.0, APEX + 1.0)
    .lineTo(28.0, APEX + 1.0)
    .lineTo(34.0, APEX + 25.0)
    .lineTo(-34.0, APEX + 25.0)
    .close()
    .extrude(4.0)
    .translate((-4.0, 0.0, 0.0))
)

result = frame.union(base).union(riser).union(keystone)