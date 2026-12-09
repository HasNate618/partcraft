import cadquery as cq

# ---------------- parameters (mm) ----------------
L = 190.0        # length along the brush axis (X)
W = 110.0        # depth (Y)
H = 16.0         # height (Z)
R = 8.0          # cradle radius
SP = 20.0        # cradle pitch along Y
N = 5            # number of cradles
CORNER = 5.0     # corner fillet radius
OVERLAP = 0.6    # groove reaches slightly above the top face (avoids tangent boolean)

# ---------------- body ----------------
body = (
    cq.Workplane("XY")
    .box(L, W, H, centered=(True, True, False))
    .edges("|Z")
    .fillet(CORNER)
)

# ---------------- cradle grooves ----------------
cz = H + OVERLAP                  # cylinder axis just above the top face -> open U cradle, no undercut
y0 = -(N - 1) * SP / 2.0
for i in range(N):
    y = y0 + i * SP
    cyl = cq.Solid.makeCylinder(
        R,
        L + 6.0,
        cq.Vector(-(L / 2.0 + 3.0), y, cz),
        cq.Vector(1, 0, 0),
    )
    body = body.cut(cyl)

result = body