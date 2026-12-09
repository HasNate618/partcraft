import cadquery as cq

# ---- dimensions (mm) ----
L    = 220.0   # base length, along the row of books
D    = 100.0   # depth, front-to-back on the shelf
HB   = 8.0     # base thickness
HP   = 150.0   # plate height (above the base)
T    = 5.0     # plate thickness
GAP  = 200.0   # clear distance between the two plates
R    = 3.0     # concave fillet where plates meet the base

xin = GAP / 2.0

# base slab sitting under the books
base = cq.Workplane("XY").box(L, D, HB, centered=(True, True, False))

# the two vertical plates, standing on the base, inner faces at +/-100
right = (cq.Workplane("XY")
         .box(T, D, HP, centered=(False, True, False))
         .translate((xin, 0, HB)))
left = (cq.Workplane("XY")
        .box(T, D, HP, centered=(False, True, False))
        .translate((-xin - T, 0, HB)))

part = base.union(right).union(left)

# soften the four concave valleys (inner AND outer plate/base junctions)
def is_valley(e):
    c = e.Center()
    if abs(c.z - HB) > 1e-6:
        return False
    return (abs(abs(c.x) - xin) < 1e-6) or (abs(abs(c.x) - (xin + T)) < 1e-6)

solid = part.val()
valley_edges = [e for e in solid.Edges() if is_valley(e)]
solid = solid.fillet(R, valley_edges)

result = cq.Workplane("XY").newObject([solid])