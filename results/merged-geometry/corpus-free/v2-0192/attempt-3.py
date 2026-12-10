import cadquery as cq

L, W, H = 130.0, 85.0, 25.0      # outer envelope
TW = 3.0                          # wall thickness
RC = 8.0                          # outer vertical corner radius
RISE = 10.0                       # floor slope over the length
FLOOR0 = 3.0                      # floor top thickness at the low end

def fz(x):
    """Height of the floor top surface at position x (low end at x = -L/2)."""
    return FLOOR0 + (x + L / 2.0) * RISE / L

# ---------- outer shell ----------
outer = (cq.Workplane("XY")
         .box(L, W, H, centered=(True, True, False))
         .edges("|Z").fillet(RC))

# ---------- interior cavity = inner prism minus wedge under the sloped floor ----------
inner = (cq.Workplane("XY")
         .box(L - 2 * TW, W - 2 * TW, H + 20.0, centered=(True, True, False))
         .translate((0, 0, -10.0))
         .edges("|Z").fillet(RC - TW))

x0, x1 = -L / 2 - 10.0, L / 2 + 10.0
wedge = (cq.Workplane("XZ")
         .polyline([(x0, -H), (x1, -H), (x1, fz(x1)), (x0, fz(x0))])
         .close()
         .extrude(W + 20.0, both=True))

result = outer.cut(inner.cut(wedge))

# ---------- three 6 mm crossbars, axis 8 mm above the (sloped) floor ----------
for x in (-32.0, 0.0, 32.0):
    zc = fz(x) + 8.0
    bar = cq.Solid.makeCylinder(3.0, W - 1.0,
                                cq.Vector(x, -(W - 1.0) / 2.0, zc),
                                cq.Vector(0, 1, 0))
    result = result.union(cq.Workplane("XY").add(bar))

# ---------- four 5 mm drainage slots through the floor at the low end ----------
for y in (-27.0, -9.0, 9.0, 27.0):
    slot = (cq.Workplane("XY").box(26.0, 5.0, 24.0)
            .translate((-48.0, y, 5.0)))
    result = result.cut(slot)

# ---------- soften the rim ----------
top_edges = [e for e in result.edges().vals() if abs(e.Center().z - H) < 1e-6]
result = result.newObject(top_edges).fillet(0.8)
result = result.clean()