import cadquery as cq

# ---- Book weight / page keeper -------------------------------------------
# Sits across the open gutter of a book, wings resting on both pages.
# X = across the book, Y = along the spine, Z = up. Prints flat, no supports.

L   = 85.0     # half span across the book (170 mm overall)
W   = 30.0     # width along the spine
H   = 24.0     # height of the central grip hump

# Top surface: thin at the page tips, big rounded grip in the middle
top_pts = [
    (-L,    4.0),
    (-60.0, 6.2),
    (-34.0, 9.0),
    (-20.0, 20.0),
    (0.0,  H),
    (20.0,  20.0),
    (34.0,  9.0),
    (60.0,  6.2),
    (L,     4.0),
]

# Underside relief so the weight straddles the raised gutter (45 deg walls =
# printable bridge, no support needed)
r_out  = 16.0
r_in   = 10.0
relief = 6.0

profile = (
    cq.Workplane("XZ")
    .moveTo(-L, 0.0)
    .lineTo(-r_out, 0.0)
    .lineTo(-r_in, relief)
    .lineTo(r_in, relief)
    .lineTo(r_out, 0.0)
    .lineTo(L, 0.0)
    .lineTo(L, 4.0)
    .spline(list(reversed(top_pts))[1:], includeCurrent=True)
    .close()
)

body = profile.extrude(W / 2.0, both=True)

# --- grip grooves on the underside of each wing ---------------------------
# Long axis along the spine, so they bite against a page sliding out sideways
for xg in (-68.0, -50.0, -32.0, 32.0, 50.0, 68.0):
    groove = (
        cq.Workplane("XY")
        .box(2.4, 22.0, 2.0, centered=(True, True, False))
        .translate((xg, 0.0, -1.1))
    )
    body = body.cut(groove)


def soften_end(solid, side):
    """Round the cap on one end, falling back to smaller radii then a chamfer."""
    for r in (2.5, 2.0, 1.5, 1.0):
        try:
            s = solid.faces(side).edges().fillet(r)
            if s.val().isValid():
                return s
        except Exception:
            pass
    try:
        s = solid.faces(side).edges().chamfer(1.0)
        if s.val().isValid():
            return s
    except Exception:
        pass
    return solid


body = soften_end(body, ">Y")
body = soften_end(body, "<Y")

result = body