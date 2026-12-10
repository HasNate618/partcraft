import cadquery as cq

# ---------------- parameters (mm) ----------------
L, W, H = 400.0, 100.0, 90.0     # length (X), trough width (Y), height (Z)
T, F = 3.0, 4.0                  # wall thickness, floor thickness
RAIL = 40.0                      # rail width gripped by the hook channel
HOOK = 60.0                      # hook channel depth, measured down from the top

Y0 = -W / 2.0                    # trough back face                (-50)
Y1 = Y0 - RAIL                   # inner face of hook plate        (-90)
Y2 = Y1 - T                      # outer face of hook plate        (-93)

def blk(x0, x1, y0, y1, z0, z1):
    """Axis aligned block from min/max corners."""
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0, centered=(True, True, False))
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0)))

# ---------------- trough body ----------------
part = blk(-L / 2, L / 2, Y0, W / 2, 0, H)

# ---------------- hook channel on the back ----------------
# top bridge: closes the channel over the rail (slight overlap into back wall for a robust fuse)
part = part.union(blk(-L / 2, L / 2, Y2, Y0 + 1.0, H - T, H))
# outer hook plate: hangs 60 mm down from the top, 40 mm clear gap to the back wall
part = part.union(blk(-L / 2, L / 2, Y2, Y1, H - HOOK, H))

# ---------------- hollow the trough (open top) ----------------
part = part.cut(blk(-L / 2 + T, L / 2 - T, Y0 + T, W / 2 - T, F, H + 1))

# ---------------- four 6 mm drain holes in the floor ----------------
drains = (cq.Workplane("XY")
          .pushPoints([(-150, 0), (-50, 0), (50, 0), (150, 0)])
          .circle(3.0)
          .extrude(F + 2)
          .translate((0, 0, -1)))
part = part.cut(drains)

result = part