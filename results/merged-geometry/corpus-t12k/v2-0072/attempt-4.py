import cadquery as cq

W = 70.0          # width of the clamp (along X)
XB = W / 2.0

# ---- 2D profile of the clamp (global Y = bench depth, global Z = height) -----
# bench top plane is z = 0, bench front edge at y = 0, bench body at y > 0
pts = [
    (-26.0,  10.0),   # top-outboard corner of upper plate
    ( 38.0,  10.0),   # plate top surface, stops at the stop wall
    ( 38.0,  34.0),   # stop wall, outboard face
    ( 50.0,  34.0),   # stop wall top
    ( 50.0,   0.0),   # stop wall inboard (bag) face down to bench plane
    (-16.0,   0.0),   # underside of upper plate (bench contact)
    (-16.0, -28.5),   # down the inboard face of the outer web
    ( 30.0, -28.5),   # lower jaw top surface (spring face)
    ( 46.0, -33.5),   # lead-in ramp
    ( 46.0, -38.0),   # jaw tip
    (-16.0, -34.0),   # jaw bottom back to web
    (-26.0, -34.0),   # web bottom
]

body = (
    cq.Workplane("YZ")
    .moveTo(*pts[0])
    .polyline(pts[1:])
    .close()
    .extrude(W, both=True)
)

def e_at(sol, y, z):
    sel = cq.selectors.NearestToPointSelector((0.0, y, z))
    return sol.edges(sel)

# --- fillets on the profile edges (all parallel to X) -------------------------
fillets = [
    ((-26.0,  10.0), 6.0),   # outer top corner
    (( 38.0,  10.0), 5.0),   # plate -> stop wall (concave)
    (( 38.0,  34.0), 2.5),   # stop wall outer top
    (( 50.0,  34.0), 3.0),   # stop wall inner top
    ((-16.0,   0.0), 4.0),   # web inboard face -> plate underside (concave)
    ((-16.0, -28.5), 4.0),   # jaw root (concave) - spring root relief
    (( 30.0, -28.5), 3.0),   # start of lead-in ramp
    (( 46.0, -33.5), 2.0),   # jaw tip top
    (( 46.0, -38.0), 2.0),   # jaw tip bottom
    ((-26.0, -34.0), 4.0),   # web bottom outboard corner
]

log = []
for (y, z), r in fillets:
    try:
        body = e_at(body, y, z).fillet(r)
        log.append((y, z, r, "ok"))
    except Exception as ex:
        log.append((y, z, r, str(ex)[:40]))

# --- plan fillets: round the vertical edges on both side faces ----------------
try:
    body = body.edges("|Z").fillet(2.5)
    log.append("plan ok")
except Exception as ex:
    log.append("plan:" + str(ex)[:40])

# --- lanyard / hang hole through the stop wall --------------------------------
hole = cq.Workplane("YZ").moveTo(44.0, 22.0).circle(3.0).extrude(W + 20, both=True)
body = body.cut(hole)

print("LOG", log)
result = body