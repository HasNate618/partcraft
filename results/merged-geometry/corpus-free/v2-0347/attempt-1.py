import cadquery as cq

L, W, H = 120.0, 80.0, 45.0
t = 2.5           # wall and floor thickness
r = 4.0           # vertical corner radius

# Outer envelope, filleted on the four vertical edges
outer = cq.Workplane("XY").box(L, W, H, centered=(True, True, False))
outer = outer.edges("|Z").fillet(r)

# Inner cavity: same corner radius reduced by wall thickness, open at top
inner = (
    cq.Workplane("XY")
    .workplane(offset=t)
    .rect(L - 2 * t, W - 2 * t)
    .extrude(H)                      # extrude past the rim so it cuts through
)
inner = inner.edges("|Z").fillet(r - t)

result = outer.cut(inner)
result = result.clean()