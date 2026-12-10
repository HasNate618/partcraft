import cadquery as cq

OUT = 200.0       # outer footprint, mm
H = 60.0          # overall height, mm
T = 2.0           # wall thickness (outer + dividers), mm
BASE = 2.0        # base thickness, mm
N = 4             # cells per side -> 16 cells
HOLE_D = 3.0      # drain hole diameter, mm

inner = OUT - 2 * T                                  # 196 internal span
pitch = (inner - (N - 1) * T) / N                    # cell size (fits 200 outer)
step = pitch + T

# --- outer shell -------------------------------------------------------
tray = cq.Workplane("XY").box(OUT, OUT, H, centered=(True, True, False))

cavity = (cq.Workplane("XY")
          .box(inner, inner, H - BASE, centered=(True, True, False))
          .translate((0, 0, BASE)))
tray = tray.cut(cavity)

# --- interior divider grid (full height, flush with rim) ----------------
wall_h = H - BASE
for i in range(N - 1):
    p = -inner / 2 + pitch + T / 2 + i * step
    tray = tray.union(cq.Workplane("XY")
                      .box(T, inner, wall_h, centered=(True, True, False))
                      .translate((p, 0, BASE)))
    tray = tray.union(cq.Workplane("XY")
                      .box(inner, T, wall_h, centered=(True, True, False))
                      .translate((0, p, BASE)))

# --- drain holes, one per cell, through the base -----------------------
centers = []
for i in range(N):
    cx = -inner / 2 + pitch / 2 + i * step
    for j in range(N):
        cy = -inner / 2 + pitch / 2 + j * step
        centers.append((cx, cy))

holes = (cq.Workplane("XY").workplane(offset=-1.0)
         .pushPoints(centers).circle(HOLE_D / 2.0).extrude(BASE + 2.0))
tray = tray.cut(holes)

result = tray