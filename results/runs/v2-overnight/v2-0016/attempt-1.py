import cadquery as cq

# Shallow printer-bed tool tray
# Outer size 210 x 140 x 18 mm, z=0 at bottom face
# Floor thickness 12 mm, raised lip 6 mm tall above the floor (total height 18 mm)
# Lip wall thickness 4 mm, inner vertical corners filleted R3
L, W, H = 210.0, 140.0, 18.0
lip_w = 4.0          # lip wall thickness
lip_h = 6.0          # lip height above cavity floor
floor_t = H - lip_h  # 12 mm floor
fil = 3.0            # inside corner fillet radius

# Outer body
tray = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))

# Cavity: 6 mm deep pocket from the top, vertical corners filleted R3
cav = (
    cq.Workplane("XY")
    .box(L - 2 * lip_w, W - 2 * lip_w, lip_h + 1.0, centered=(True, True, False))
    .translate((0, 0, floor_t))
    .edges("|Z")
    .fillet(fil)
)
tray = tray.cut(cav)

# Finger scallop: 40 mm wide half-round notch through the front lip,
# cut down to the cavity floor so a finger can reach under tools
scallop = (
    cq.Workplane("XY")
    .circle(20.0)
    .extrude(lip_h + 2.0)
    .translate((0, -W / 2.0, floor_t))
)
tray = tray.cut(scallop)

# Four disc-magnet pockets on the underside: dia 6.5 x 2.5 deep,
# centres 15 mm in from each corner
for sx in (-1, 1):
    for sy in (-1, 1):
        pocket = (
            cq.Workplane("XY")
            .circle(3.25)
            .extrude(2.5)
            .translate((sx * (L / 2.0 - 15.0), sy * (W / 2.0 - 15.0), 0))
        )
        tray = tray.cut(pocket)

result = tray