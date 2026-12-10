import cadquery as cq

# ---------- dimensions ----------
W, D, H = 72.0, 54.0, 68.0          # pot outer width / depth / height
PT = 11.0                            # back plate thickness (y)
PH = 86.0                            # back plate height (tab above rim)
PR = 8.0                             # back plate top corner radius
WALL = 4.0
FLOOR = 8.0

# ---------- back plate (extruded on XZ plane, spans y 0..PT) ----------
plate = (
    cq.Workplane("XZ")
    .moveTo(-W / 2, 0)
    .lineTo(W / 2, 0)
    .lineTo(W / 2, PH - PR)
    .threePointArc((W / 2 - PR + PR * 0.70711, PH - PR + PR * 0.70711), (W / 2 - PR, PH))
    .lineTo(-(W / 2 - PR), PH)
    .threePointArc((-(W / 2 - PR + PR * 0.70711), PH - PR + PR * 0.70711), (-W / 2, PH - PR))
    .lineTo(-W / 2, 0)
    .close()
    .extrude(-PT)
)

# ---------- pot body ----------
pot = (
    cq.Workplane("XY")
    .moveTo(-W / 2, 0)
    .lineTo(W / 2, 0)
    .lineTo(W / 2, D - 12)
    .threePointArc((W / 2 - 12 + 12 * 0.70711, D - 12 + 12 * 0.70711), (W / 2 - 12, D))
    .lineTo(-(W / 2 - 12), D)
    .threePointArc((-(W / 2 - 12 + 12 * 0.70711), D - 12 + 12 * 0.70711), (-W / 2, D - 12))
    .lineTo(-W / 2, 0)
    .close()
    .extrude(H)
)
pot = pot.edges("<Z").fillet(3.0)

body = plate.union(pot)

# ---------- soil cavity ----------
cav = (
    cq.Workplane("XY")
    .workplane(offset=FLOOR)
    .moveTo(-(W / 2 - WALL), PT)
    .lineTo(W / 2 - WALL, PT)
    .lineTo(W / 2 - WALL, D - WALL - 8)
    .threePointArc(
        (W / 2 - WALL - 8 + 8 * 0.70711, D - WALL - 8 + 8 * 0.70711), (W / 2 - WALL - 8, D - WALL)
    )
    .lineTo(-(W / 2 - WALL - 8), D - WALL)
    .threePointArc(
        (-(W / 2 - WALL - 8 + 8 * 0.70711), D - WALL - 8 + 8 * 0.70711), (-(W / 2 - WALL), D - WALL - 8)
    )
    .lineTo(-(W / 2 - WALL), PT)
    .close()
    .extrude(H - FLOOR + 2)
)

# ---------- keyhole pocket in the wall-facing side (self-supporting teardrop) ----------
r = 4.75            # screw head clearance radius
zc = 76.0           # head centre height
w = 2.4             # slot half width (4.8 wide)
zb = 68.0           # slot bottom
dz = (r * r - w * w) ** 0.5
tx = r * 0.70710678
apex = zc + r * 1.41421356
key = (
    cq.Workplane("XZ")
    .moveTo(-w, zb)
    .lineTo(-w, zc - dz)
    .threePointArc((-r, zc), (-tx, zc + tx))
    .lineTo(0, apex)
    .lineTo(tx, zc + tx)
    .threePointArc((0, zc - r), (w, zc - dz))
    .lineTo(w, zb)
    .close()
    .extrude(-6.0)
)

result = body.cut(cav).cut(key)