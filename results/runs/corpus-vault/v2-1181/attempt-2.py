import cadquery as cq

# ------------------------------------------------------------------
#  Shelf anti-sag support bracket  (units: mm)
#  Bolts flat to the wall, a 150 mm arm carries the shelf, and a
#  full depth diagonal web carries the front load back into the wall.
# ------------------------------------------------------------------
W  = 30.0     # bracket width  (X)
T  = 8.0      # wall plate thickness (Y)
H  = 130.0    # overall height / top of arm (Z)
L  = 150.0    # arm reach measured from the wall face (Y)
TA = 8.0      # arm thickness (Z)
Z0 = 20.0     # height at which the diagonal meets the wall plate
D  = 4.5      # M4 clearance hole
CS = 9.0      # 90 deg countersink for an M4 flat head


def edge_at(y, z, tol=1.5):
    """Select the edges whose midpoint sits at (y, z), whatever their x."""
    def sel(objs):
        out = []
        for e in objs:
            bb = e.BoundingBox()
            cy = (bb.ymin + bb.ymax) / 2.0
            cz = (bb.zmin + bb.zmax) / 2.0
            if abs(cy - y) < tol and abs(cz - z) < tol:
                out.append(e)
        return out
    return sel


# ---------- 2D side profile (workplane YZ: local x -> Y, local y -> Z)
pts = [(0.0, 0.0), (T, 0.0), (T, Z0), (L, H - TA), (L, H), (0.0, H)]
body = cq.Workplane("YZ").polyline(pts).close().extrude(W)

# ---------- soften the corners of the side profile
body = body.edges(edge_at(L, H)).fillet(3.0)         # arm tip, top
body = body.edges(edge_at(L, H - TA)).fillet(2.0)    # arm tip, underside
body = body.edges(edge_at(T, Z0)).fillet(6.0)        # web root (stress riser)
body = body.edges(edge_at(T, 0.0)).fillet(4.0)       # wall plate foot

# ---------- lightening window through the web (12 mm web left all round)
window = cq.Workplane("YZ").polyline([(20.0, 43.4), (20.0, 110.0), (112.7, 110.0)]).close()
body = body.cut(window.extrude(W))
body = body.edges(edge_at(20.0, 43.4)).fillet(6.0)
body = body.edges(edge_at(20.0, 110.0)).fillet(6.0)
body = body.edges(edge_at(112.7, 110.0)).fillet(6.0)

# ---------- wall fixing holes: 3 x M4 flat head, countersunk
zs = [30.0, 72.0, 114.0]
body = body.cut(
    cq.Workplane("XZ").pushPoints([(W / 2, z) for z in zs]).circle(D / 2).extrude(-(T + 4))
)
for z in zs:
    cone = cq.Solid.makeCone(CS / 2, 0.0, CS / 2, cq.Vector(W / 2, T, z), cq.Vector(0, -1, 0))
    body = body.cut(cq.Workplane("XY").newObject([cone]))

# ---------- blind holes up into the shelf so it cannot creep forward
body = body.cut(
    cq.Workplane("XY", origin=(0, 0, H))
    .pushPoints([(W / 2, 40.0), (W / 2, 118.0)])
    .circle(2.25)
    .extrude(-10.0)
)

result = body