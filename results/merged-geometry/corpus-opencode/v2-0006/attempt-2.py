import cadquery as cq

L = 100.0        # length, heel -> nose
W = 45.0         # width at the heel
H = 30.0         # height at the heel
NW = 8.0         # width at the nose
NH = 3.0         # height at the nose
R_CORNER = 3.0

def half_width(x):
    return W / 2.0 - (W / 2.0 - NW / 2.0) * x / L

# ---------- footprint (plan view), vertical corners rounded ----------
body = (
    cq.Workplane("XY")
    .polyline([(0, -W / 2), (L, -NW / 2), (L, NW / 2), (0, W / 2)])
    .close()
    .extrude(H)
    .edges("|Z")
    .fillet(R_CORNER)
)

# ---------- sloped top face: 30 mm at heel down to 3 mm at nose ----------
slope_cut = (
    cq.Workplane("XZ")
    .polyline([(-20, H), (L, NH), (L, H + 20), (-20, H + 20)])
    .close()
    .extrude(80, both=True)
)
body = body.cut(slope_cut)

# ---------- 6 mm lanyard hole, vertical through the heel ----------
lanyard = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .center(12, 0)
    .circle(3.0)
    .extrude(H + 20)
)
body = body.cut(lanyard)

# ---------- 20 mm rubber-grip recess in the underside ----------
gx0, gx1, inset, depth = 35.0, 55.0, 4.0, 4.0
gp = [
    (gx0, -(half_width(gx0) - inset)),
    (gx1, -(half_width(gx1) - inset)),
    (gx1,  (half_width(gx1) - inset)),
    (gx0,  (half_width(gx0) - inset)),
]
grip = (
    cq.Workplane("XY")
    .workplane(offset=-1.0)
    .polyline(gp).close()
    .extrude(depth + 1.0)
)
body = body.cut(grip)

result = body