import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W = 110.0, 80.0     # overall footprint  (x, y)
H = 30.0               # height of tall storage section
HL = 12.0              # height of low "used bag" rest tray
R = 10.0               # outer corner radius
WALL = 3.0             # wall thickness
FLOOR = 4.0            # base thickness
STEP_X = -18.0         # x of the step between tall and low sections

# ---------------- low base plate (full footprint) ----------------
base = (
    cq.Workplane("XY")
    .rect(L, W)
    .extrude(HL)
    .edges("|Z")
    .fillet(R)
)

# ---------------- tall storage section (right hand side) ----------------
tall = (
    cq.Workplane("XY")
    .workplane(offset=HL)
    .rect(L, W)
    .extrude(H - HL)
    .edges("|Z")
    .fillet(R)
)
# trim off everything left of the step
tall = tall.cut(
    cq.Workplane("XY").box(60.0, W + 6.0, H + 2.0).translate((STEP_X - 30.0, 0.0, H / 2.0))
)
# soften the two vertical edges created by the step
step_edges = [e for e in tall.edges("|Z").vals() if abs(e.Center().x - STEP_X) < 0.05]
tall = tall.newObject(step_edges).fillet(3.0)

result = base.union(tall)

# ---------------- cavity for the stack of fresh tea bags ----------------
fresh = (
    cq.Workplane("XY")
    .box(67.0, 74.0, 28.0)
    .translate((18.5, 0.0, FLOOR + 14.0))
)

# ---------------- shallow tray for used tea bags ----------------
rest = (
    cq.Workplane("XY")
    .box(34.0, 74.0, 28.0)
    .translate((-35.0, 0.0, FLOOR + 14.0))
)

# ---------------- finger scoop in the front wall of the storage bay ----------------
notch = cq.Workplane("XY").newObject([
    cq.Solid.makeCylinder(11.0, 6.0, cq.Vector(18.5, -42.0, H), cq.Vector(0.0, 1.0, 0.0))
])

result = result.cut(fresh).cut(rest)  # TEMP: notch check

# ---------------- ribs in the rest tray (keep a wet bag out of the puddle) ----------------
for xc in (-45.5, -35.0, -24.5):
    rib = (
        cq.Workplane("XY")
        .box(3.0, 68.0, 8.0)
        .translate((xc, 0.0, 7.0))
    )
    result = result.union(rib)