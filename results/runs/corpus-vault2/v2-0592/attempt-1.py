import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 180.0, 120.0, 28.0      # outer footprint / height
WALL, FLOOR = 2.5, 2.5            # shell wall & floor thickness
CR = 8.0                          # outer corner radius
DIV_H = 22.0                      # divider height (below the rim)
RIM_F = 1.0                       # rounded top rim

IX, IY = L / 2 - WALL, W / 2 - WALL   # interior half sizes (87.5 / 57.5)

# ---- shell ----
outer = cq.Workplane("XY").rect(L, W).extrude(H).edges("|Z").fillet(CR)
cavity = (cq.Workplane("XY")
          .rect(L - 2 * WALL, W - 2 * WALL)
          .extrude(H)
          .edges("|Z").fillet(CR - WALL)
          .translate((0, 0, FLOOR)))
tray = outer.cut(cavity)
tray = tray.edges(">Z").fillet(RIM_F)

# ---- divider grid (creates 6 compartments of different sizes) ----
def wall_box(x0, x1, y0, y1, z1=DIV_H):
    return (cq.Workplane("XY")
            .moveTo((x0 + x1) / 2, (y0 + y1) / 2)
            .rect(x1 - x0, y1 - y0)
            .extrude(z1))

for x0, x1, y0, y1 in [
    (-21.0, -19.0, -IY, IY),    # long divider: left column / right column
    (-IX, -21.0, 19.0, 21.0),   # splits left column
    (-19.0, IX, 24.0, 26.0),    # splits right column (upper)
    (-19.0, IX, -11.0, -9.0),   # splits right column (lower)
    (20.0, 22.0, 26.0, IY),     # splits top-right compartment
]:
    tray = tray.union(wall_box(x0, x1, y0, y1))

# ---- upright hex sockets for 1/4" driver bits ----
PILLAR_R, PILLAR_TOP, POCKET_D = 6.0, 16.0, 11.0
AF = 6.7                                        # across flats (6.35 nominal)
HEX_D = AF / 0.8660254037844386                 # circumscribed dia for polygon()

for bx in (32.25, 47.25, 62.25, 77.25):
    by = 41.75
    tray = tray.union(
        cq.Workplane("XY").moveTo(bx, by).circle(PILLAR_R).extrude(PILLAR_TOP)
    )
    pocket = (cq.Workplane("XY")
              .workplane(offset=PILLAR_TOP)
              .moveTo(bx, by)
              .polygon(6, HEX_D)
              .extrude(-POCKET_D))
    tray = tray.cut(pocket)

result = tray