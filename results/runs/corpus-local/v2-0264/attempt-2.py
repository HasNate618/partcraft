import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 300.0, 70.0, 70.0      # assembled length (X), width (Y), trough depth (Z)
T = 3.0                          # side/front wall + floor thickness
BP_T = 6.0                       # reinforced back / hanging plate thickness
BP_EXT = 30.0                    # back plate height above the rim
NOTCH_W, NOTCH_D = 21.0, 12.0    # hook notch (fits over a 20 mm rail)
DRAIN_D = 5.0                    # drain holes in the floor

SEAM = 40.0                      # x of the joint plane (keeps notch in long half)
LAP = 8.0                        # half-lap length
GAP = 6.0                        # gap between the two halves in the print layout


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(True, False, False))
            .translate(((x0 + x1) / 2.0, y0, z0)))


def drains(solid, xs):
    for x in xs:
        solid = solid.cut(
            cq.Workplane("XY").workplane(offset=-1.0)
            .center(x, (BP_T + W - T) / 2.0)
            .circle(DRAIN_D / 2.0).extrude(T + 2.0))
    return solid


# ================= long half A  (x = -150 .. 40) =================
A = box(-L / 2, SEAM - LAP, 0, W, 0, H)                              # trough body
A = A.union(box(-L / 2, SEAM - LAP, 0, BP_T, 0, H + BP_EXT))          # back / hang plate
# half-lap: last 8 mm keeps only the inner skin of every wall
A = A.union(box(SEAM - LAP, SEAM, T, W - T / 2, T / 2, H))            # lap walls
A = A.union(box(SEAM - LAP, SEAM, T, BP_T, H, H + BP_EXT))            # lap back-plate top
A = A.cut(box(-L / 2 - T, SEAM, BP_T, W - T, T, H + 10))              # cavity (open top)
A = A.cut(box(-NOTCH_W / 2, NOTCH_W / 2, -2, BP_T + 2,             # 12 mm hook notch
              H + BP_EXT - NOTCH_D, H + BP_EXT + 2))
A = drains(A, (-100.0, 0.0))

# ================= short half B  (x = 32 .. 150) =================
B = box(SEAM, L / 2, 0, W, 0, H)                                     # trough body
B = B.union(box(SEAM, L / 2, 0, BP_T, 0, H + BP_EXT))                # back / hang plate
# half-lap: first 8 mm keeps only the outer skin of every wall
B = B.union(box(SEAM - LAP, SEAM, 0, W, 0, H))                       # lap shell
B = B.union(box(SEAM - LAP, SEAM, 0, BP_T, 0, H + BP_EXT))           # lap shell, plate
B = B.cut(box(SEAM - LAP, SEAM, T, W - T / 2, T / 2, H + 10))        # enlarged cavity (lap)
B = B.cut(box(SEAM, L / 2 + T, BP_T, W - T, T, H + 10))              # main cavity
B = drains(B, (100.0,))

# ---- place B beside A for printing (rotate 180 deg, stand it next to A) ----
Bp = B.rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 2 * W + GAP, 0))

# ---- break-away tab so the pair is one watertight printable solid ----
tab = box(-140, -120, W - 2, 2 * W + GAP - W + 2.5, 0, 6)

result = A.union(Bp).union(tab)