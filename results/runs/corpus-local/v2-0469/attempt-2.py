import cadquery as cq
import math

W, D, H = 60.0, 40.0, 80.0      # X width, Y depth (0=back, 40=front), Z height
SEAT_Z = 44.0                   # phone seat floor height
BACK_Y = 20.0                   # backrest foot (12 mm gap to lip inner face)
LIP_T = 8.0                     # front lip thickness
LIP_H = 8.0                     # front lip height above seat
TAN20 = math.tan(math.radians(20.0))   # backrest is 70 deg from horizontal

# ---------------- body ----------------
body = cq.Workplane("XY").box(W, D, H, centered=(True, False, False))
body = body.edges("|Z").fillet(5.0)

# ---------------- phone pocket (70 deg backrest, 8 mm lip) ----------------
top_y = BACK_Y - (H - SEAT_Z) * TAN20      # backrest at top face
lip_y = D - LIP_T                          # lip inner face
lip_top = SEAT_Z + LIP_H

pocket = (cq.Workplane("YZ")
          .polyline([(BACK_Y, SEAT_Z), (top_y, H), (D, H), (D, lip_top),
                     (lip_y, lip_top), (lip_y, SEAT_Z)])
          .close().extrude(W / 2, both=True))
body = body.cut(pocket)

# ---------------- rear vent-vane clip slot: 35 wide, 4 mm throat ----------------
clip = (cq.Workplane("YZ")
        .polyline([(0, 14.0), (12.0, 14.0), (12.0, 30.0), (6.0, 18.0), (0, 18.0)])
        .close().extrude(17.5, both=True))          # 35 mm wide
body = body.cut(clip)

# ---------------- hollow base, 5 mm walls ----------------
cavity = (cq.Workplane("YZ")
          .polyline([(16.0, -1.0), (16.0, 14.0), (34.0, 39.0), (35.0, 39.0), (35.0, -1.0)])
          .close().extrude(25.0, both=True))
body = body.cut(cavity)

# ---------------- 10 mm cable notch through the seat ----------------
notch = cq.Workplane("XY").box(10, 10, 26).translate((0, 23, 33))
body = body.cut(notch)

result = body