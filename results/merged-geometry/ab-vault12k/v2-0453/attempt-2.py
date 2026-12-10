import cadquery as cq
import math

# ---------------- parameters ----------------
W = 110.0        # overall width  (X)
D = 80.0         # overall depth  (Y), back face at y = 0
H = 95.0         # overall height (Z)
BASE_H = 20.0    # solid base height / seat level
LIP_H = 10.0     # lip height above the seat
LIP_T = 5.0      # wall / lip thickness
SLOT_W = 12.0    # slot width (phone is 10 mm thick)
WALL = 5.0       # shell wall thickness
POCKET_D = 30.0  # weight pocket diameter
POCKET_H = 15.0  # weight pocket height
CH_W = 8.0       # cable channel width
CH_H = 8.0       # cable channel height

ang = math.radians(25.0)          # angled front face, 25 deg from vertical
t = math.tan(ang)
off = WALL / math.cos(ang)        # horizontal offset giving a 5 mm thick tilted wall

seat_y = D - LIP_T - SLOT_W       # 63  -> slot front/back limits
seat_z = BASE_H                   # 20  -> phone rests here
lip_top = seat_z + LIP_H          # 30

# ---------------- outer solid: wedge with phone slot notch ----------------
top_y = seat_y - (H - seat_z) * t        # y of angled face at z = H
outer_pts = [
    (0.0, 0.0),                 # back bottom
    (D, 0.0),                   # front bottom
    (D, lip_top),               # front face (lip outer)
    (D - LIP_T, lip_top),       # top of lip
    (D - LIP_T, seat_z),        # lip inner face down to seat
    (seat_y, seat_z),           # seat (slot floor), 12 mm wide
    (top_y, H),                 # angled phone rest, 25 deg from vertical
    (0.0, H),                   # top face
]
body = cq.Workplane("YZ").polyline(outer_pts).close().extrude(W)

# ---------------- hollow shell: 5 mm walls ----------------
cz0 = seat_z + WALL                      # 25  (5 mm floor above the seat)
cz1 = H - WALL                           # 90  (5 mm roof)
y_in0 = (seat_y - (cz0 - seat_z) * t) - off
y_in1 = (seat_y - (cz1 - seat_z) * t) - off
cav_pts = [(WALL, cz0), (y_in0, cz0), (y_in1, cz1), (WALL, cz1)]
cavity = (cq.Workplane("YZ", origin=(WALL, 0, 0))
          .polyline(cav_pts).close().extrude(W - 2 * WALL))
body = body.cut(cavity)

# ---------------- 30 mm dia x 15 mm tall weight pocket (open underneath) ----------------
pocket = (cq.Workplane("XY", origin=(W / 2, 35.0, -1.0))
          .circle(POCKET_D / 2).extrude(POCKET_H + 1.0))
body = body.cut(pocket)

# ---------------- 8 mm cable channel out the back to the slot ----------------
channel = (cq.Workplane("XY", origin=(W / 2 - CH_W / 2, -1.0, seat_z))
           .box(CH_W, seat_y + 1.0 + 1.0, CH_H, centered=False))
body = body.cut(channel)

# ---------------- round the four outer vertical corners ----------------
corners = body.edges("|Z").filter(
    lambda e: (e.center().x < 0.1 or e.center().x > W - 0.1)
    and (e.center().y < 0.1 or e.center().y > D - 0.1)
)
result = corners.fillet(8.0)