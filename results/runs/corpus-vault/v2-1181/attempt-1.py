import cadquery as cq

# ------------------------------------------------------------------
#  Shelf anti-sag support bracket  (units: mm)
#  Bolts flat to the wall, a 150 mm arm carries the shelf, and a
#  full-depth diagonal web carries the front load back into the wall.
# ------------------------------------------------------------------
W  = 30.0     # bracket width  (X)
T  = 8.0      # wall plate thickness (Y)
H  = 130.0    # overall height / top of arm (Z)
L  = 150.0    # arm reach measured from the wall face (Y)
TA = 8.0      # arm thickness (Z)
Z0 = 20.0     # height at which the diagonal meets the wall plate
D  = 4.5      # M4 clearance hole
CS = 9.0      # 90 deg countersink for an M4 flat head

# ---------- 2D side profile (workplane YZ: local x -> Y, local y -> Z)
pts = [(0.0, 0.0), (T, 0.0), (T, Z0), (L, H - TA), (L, H), (0.0, H)]

def at(y, z):
    return cq.selectors.NearestToPointSelector((0.0, y, z))

prof = cq.Workplane("YZ").polyline(pts).close()
prof = prof.vertices(at(L, H)).fillet(4.0)        # arm tip, top corner
prof = prof.vertices(at(L, H - TA)).fillet(3.0)   # arm tip, underside
prof = prof.vertices(at(T, Z0)).fillet(6.0)       # web root (stress riser)
prof = prof.vertices(at(T, 0.0)).fillet(4.0)      # wall plate foot

body = prof.extrude(W)

# ---------- lightening window through the web (inset 12 mm all round)
window = cq.Workplane("YZ").polyline([(20.0, 43.4), (20.0, 110.0), (112.7, 110.0)]).close()
window = window.vertices().fillet(8.0)
body = body.cut(window.extrude(W))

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