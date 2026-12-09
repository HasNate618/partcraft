import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
TILT = 20.0                      # panel lean-back angle from vertical
tr = math.radians(TILT)
st, ct, tant = math.sin(tr), math.cos(tr), math.tan(tr)

BASE_D, BASE_W, BASE_T = 140.0, 210.0, 6.0
LIP_X, LIP_H = 14.0, 34.0        # front retaining lip
LEDGE_X = 42.0                   # where the sloped panel meets the shelf
PANEL_T, PANEL_TOP = 6.0, 172.0

top_xf = LEDGE_X + (PANEL_TOP - BASE_T) * tant     # panel front face at top
top_xb = top_xf + PANEL_T / ct                     # panel back face at top
back_meet = LEDGE_X + PANEL_T / ct                 # back face meets shelf

# ---------------- main body: base + lip + sloped panel ----------------
profile = [
    (0.0, 0.0),
    (BASE_D, 0.0),
    (BASE_D, BASE_T),
    (back_meet, BASE_T),
    (top_xb, PANEL_TOP),
    (top_xf, PANEL_TOP),
    (LEDGE_X, BASE_T),
    (LIP_X, BASE_T),
    (LIP_X, LIP_H),
    (0.0, LIP_H),
]

body = (cq.Workplane("XZ")
        .polyline(profile).close()
        .extrude(BASE_W)
        .translate((0, BASE_W / 2.0, 0)))

# round the four plan-view corners
corners = body.edges("|Z").filter(
    lambda e: abs(e.Center().x) < 1e-6 or abs(e.Center().x - BASE_D) < 1e-6)
body = body.fillet(10.0, corners)

# soften the shelf / panel junction
ledge_e = body.edges("|Y").filter(
    lambda e: abs(e.Center().x - LEDGE_X) < 1e-3 and abs(e.Center().z - BASE_T) < 1e-3)
body = body.fillet(6.0, ledge_e)

# soften the lip top
lip_e = body.edges().filter(lambda e: abs(e.Center().z - LIP_H) < 1e-3)
body = body.fillet(3.0, lip_e)


# ---------------- page-keeper blades ----------------
def blade(yc, ztop=90.0, w=9.0, d1=5.0, d2=12.0):
    """Slender finger standing on the shelf, parallel to the panel,
    leaving a slot for the open pages.  Slightly springy."""
    def xt(x0, z0, z):
        return x0 + (z - z0) * tant
    x0r, z0r = LEDGE_X - d1 * ct, BASE_T + d1 * st   # rear face (page side)
    x0f, z0f = LEDGE_X - d2 * ct, BASE_T + d2 * st   # front face
    poly = [
        (xt(x0f, z0f, 0.0), 0.0),
        (xt(x0f, z0f, ztop), ztop),
        (xt(x0r, z0r, ztop), ztop),
        (xt(x0r, z0r, 0.0), 0.0),
    ]
    b = (cq.Workplane("XZ").polyline(poly).close().extrude(w)
         .translate((0, yc + w / 2.0, 0)))
    te = b.edges().filter(lambda e: abs(e.Center().z - ztop) < 1e-3)
    b = b.fillet(2.5, te)
    return b


# ---------------- rear stiffening ribs ----------------
def rib(yc, w=8.0):
    rp = [(46.0, 0.0), (88.0, 0.0), (61.0, 40.0)]
    return (cq.Workplane("XZ").polyline(rp).close().extrude(w)
            .translate((0, yc + w / 2.0, 0)))


result = body
for extra in [blade(-65.0), blade(65.0), rib(-75.0), rib(0.0), rib(75.0)]:
    result = result.union(extra)