import cadquery as cq
import math

# ---- dimensions (mm) ----
W        = 160.0   # length along the router's width direction (Y)
H        = 38.0    # overall height of the cradle
BASE_T   = 5.0     # solid base thickness
SLOT_BOT = 12.0    # flat width at the bottom of the V slot
FLARE    = 15.0    # slot wall angle from vertical (deg) -> self centering
WALL_TOP = 7.0     # horizontal wall thickness at the top rim
CH       = 1.8     # small chamfer on the outer top edge

h_slot   = H - BASE_T
top_slot = SLOT_BOT + 2.0 * h_slot * math.tan(math.radians(FLARE))
outer    = top_slot + 2.0 * WALL_TOP
o        = outer / 2.0
s        = SLOT_BOT / 2.0
ix       = top_slot / 2.0

# side profile in the XZ plane (front -> around, counter clockwise)
pts = [
    (-o, 0.0),
    ( o, 0.0),
    ( o, H - CH),
    ( o - CH, H),
    ( ix, H),
    ( s, BASE_T),
    (-s, BASE_T),
    (-ix, H),
    (-o + CH, H),
    (-o, H - CH),
]

result = (
    cq.Workplane("XZ")
    .polyline(pts)
    .close()
    .extrude(W / 2.0, both=True)   # extruded symmetric about y=0
    .edges("|Z")                   # 4 vertical outer corners
    .chamfer(2.5)
)

# soften the two inner top edges that actually touch the router body
grip_edges = [
    e for e in result.edges("|Y").vals()
    if abs(e.Center().z - H) < 1e-6 and abs(abs(e.Center().x) - ix) < 1e-3
]
result = result.newObject(grip_edges).fillet(0.8)