import cadquery as cq

# ---------------- dimensions (mm) ----------------
OD       = 150.0     # outer diameter
H        = 35.0      # overall height
RIM      = 3.0       # side wall / rim thickness
FLOOR    = 2.0       # floor thickness
DIV      = 2.0       # radial divider thickness
BOSS_D   = 14.0      # centre boss diameter

Ro = OD / 2.0
Ri = Ro - RIM        # inner radius

# ---------------- outer shell with integral floor ----------------
tray = (
    cq.Workplane("XY")
    .circle(Ro)
    .extrude(H)
    .faces(">Z").workplane()
    .circle(Ri)
    .cutBlind(-(H - FLOOR))
)

# ---------------- centre boss (ties all dividers together) ----------------
boss = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR - 1.0)
    .circle(BOSS_D / 2.0)
    .extrude(H - FLOOR + 1.0)
)

# ---------------- radial dividers: 2 crossing walls -> 4 equal sectors ----------------
def divider(angle):
    return (
        cq.Workplane("XY")
        .workplane(offset=FLOOR - 1.0)
        .rect(2.0 * (Ri + 1.0), DIV)      # runs from centre out into the wall
        .extrude(H - FLOOR + 1.0)
        .rotate((0, 0, 0), (0, 0, 1), angle)
    )

result = tray.union(boss)
for a in (0.0, 90.0):
    result = result.union(divider(a))

result = result.clean()