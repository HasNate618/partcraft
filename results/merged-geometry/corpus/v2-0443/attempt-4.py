import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
W        = 70.0     # overall width  (X)
BASE_D   = 50.0     # overall depth  (Y)
BASE_T   = 6.0      # body / base plate thickness
LIP_T    = 6.0      # front lip thickness
LIP_H    = 8.0      # lip height above the tray floor
TOP_H    = 65.0     # overall height of the backrest
RAKE     = 20.0     # backrest rake from vertical (deg)
PHONE_T  = 9.0      # handset thickness
CLEAR    = 1.0      # clearance lip -> handset front face
BACK_T   = 6.0      # backrest thickness (perpendicular)

ra  = math.radians(RAKE)
run = (TOP_H - BASE_T) * math.tan(ra)      # horizontal run of the rake
t_h = BACK_T / math.cos(ra)                # horizontal thickness of the backrest
p_h = PHONE_T / math.cos(ra)               # horizontal thickness of the handset

fb = LIP_T + CLEAR + p_h    # backrest front face @ tray floor
ft = fb + run               # backrest front face @ top
bb = fb + t_h               # backrest back  face @ tray floor
bt = bb + run               # backrest back  face @ top
tp = bt - t_h               # backrest front face @ top

# ---------------- side profile (Y-Z), extruded across the width ----------------
prof = [(0.0, 0.0), (BASE_D, 0.0), (BASE_D, BASE_T),
        (bb, BASE_T), (bt, TOP_H), (tp, TOP_H),
        (fb, BASE_T), (LIP_T, BASE_T), (LIP_T, BASE_T + LIP_H), (0.0, BASE_T + LIP_H)]

part = cq.Workplane("YZ").polyline(prof).close().extrude(W)

def fillet_at(shape, point, radius):
    return shape.edges(cq.selectors.NearestToPointSelector(point)).fillet(radius)

# four vertical corner edges of the base / lip
for pt in [(0.0, 0.0, 7.0), (W, 0.0, 7.0), (0.0, BASE_D, 3.0), (W, BASE_D, 3.0)]:
    part = fillet_at(part, pt, 5.0)

# profile edges (run along X): base back top, tray corners, backrest top, lip
for pt, r in [((W/2, BASE_D, BASE_T), 2.0),      # base back top edge
              ((W/2, bb, BASE_T), 3.0),          # notch behind backrest (concave)
              ((W/2, bt, TOP_H), 3.0),           # backrest top back
              ((W/2, tp, TOP_H), 2.0),           # backrest top front
              ((W/2, fb, BASE_T), 2.0),          # tray floor -> backrest (concave)
              ((W/2, LIP_T, BASE_T), 2.0),       # tray floor -> lip (concave)
              ((W/2, LIP_T, BASE_T + LIP_H), 2.0),   # lip top inner
              ((W/2, 0.0, BASE_T + LIP_H), 2.0)]:    # lip top front
    try:
        nxt = fillet_at(part, pt, r)
        ok = nxt.val().isValid()
        part = nxt
        log.append(f"OK   {pt} r={r} valid={ok}")
    except Exception as exc:
        log.append(f"FAIL {pt} r={r} {exc}")

if not all(l.startswith("OK") and "valid=True" in l for l in log):
    raise RuntimeError(" || ".join(log))

# ---------------- three 4 mm drain holes through the tray floor ----------------
drills = (cq.Workplane("XY")
          .pushPoints([(15.0, 11.0), (35.0, 11.0), (55.0, 11.0)])
          .circle(2.0)
          .extrude(BASE_T + 2.0)
          .translate((0, 0, -1.0)))
part = part.cut(drills)

result = part