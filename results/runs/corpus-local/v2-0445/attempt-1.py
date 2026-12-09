import cadquery as cq

W, D, H, T = 500.0, 220.0, 90.0, 6.0
R = 3.0

# --- solid block -----------------------------------------------------------------
body = cq.Workplane("XY").box(W, D, H, centered=False)

# --- hollow out the interior: 6 mm side walls, 6 mm top, open front and back ------
inner = (
    cq.Workplane("XY")
    .box(W - 2.0 * T, D + 20.0, H - T + 1.0, centered=False)
    .translate((T, -10.0, -1.0))
)
part = body.cut(inner)

# --- 40 mm cable hole through the top, back centre -------------------------------
hole = (
    cq.Workplane("XY")
    .workplane(offset=H - T - 1.0)
    .center(W / 2.0, D - 40.0)
    .circle(20.0)
    .extrude(T + 4.0)
)
part = part.cut(hole)

# --- 3 mm fillets on the outer edges ---------------------------------------------
# four vertical corner edges (full 90 mm height)
part = part.edges("|Z").filter(lambda e: e.Length() > H - 1.0).fillet(R)
# top face perimeter (skip the cable hole rim)
part = part.faces(">Z").edges().filter(lambda e: e.geomType() != "CIRCLE").fillet(R)

result = part