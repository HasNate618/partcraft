import cadquery as cq

# ------------------------------------------------------------------
# Monitor headphone hook.
# Local 2D frame used for the side profiles (sketch plane "YZ"):
#   u = Y  (monitor front face at 0, hook projects towards -Y)
#   v = Z  (monitor top edge at 0)
# Both profiles are extruded along X (part width), then unioned.
# ------------------------------------------------------------------

# ---------- 1. Monitor clip: C-clamp that straddles the top edge ----------
# 20 mm clear gap, 45 mm long legs, 3 mm walls, 1.5 mm lead-in chamfers.
clip_pts = [
    (-3.0, -45.0),   # front leg, outer bottom
    (-3.0,   4.0),   # front leg, outer top
    (23.0,   4.0),   # back leg, outer top
    (23.0, -45.0),   # back leg, outer bottom
    (21.5, -45.0),   # back leg, bottom face -> chamfer
    (20.0, -43.5),   # back leg, inner face (chamfer end)
    (20.0,   0.0),   # back leg, inner top
    ( 0.0,   0.0),   # bridge inner face (rests on monitor top edge)
    ( 0.0, -43.5),   # front leg, inner face
    (-1.5, -45.0),   # front leg, bottom face (chamfer end)
]
clip = (
    cq.Workplane("YZ")
    .polyline(clip_pts)
    .close()
    .extrude(18.0, both=True)          # 36 mm wide
)

# ---------- 2. Headphone hook: J profile, 10 mm thick section ----------
hook = (
    cq.Workplane("YZ")
    .moveTo(-1.0, -11.0)                                   # start inside front plate
    .lineTo(-32.0, -11.0)                                  # arm runs forward
    .threePointArc((-43.3137, -15.6863), (-48.0, -27.0))   # R16 outer elbow
    .lineTo(-48.0, -63.0)                                  # straight drop
    .threePointArc((-43.3137, -74.3137), (-32.0, -79.0))   # R16 outer bottom
    .lineTo(-32.0, -69.0)                                  # tip face (10 mm)
    .threePointArc((-36.2426, -67.2426), (-38.0, -63.0))   # R6 inner bottom
    .lineTo(-38.0, -27.0)                                  # inner back wall
    .threePointArc((-36.2426, -22.7574), (-32.0, -21.0))   # R6 inner elbow
    .lineTo(-1.0, -21.0)                                   # arm underside
    .close()
    .extrude(12.0, both=True)          # 24 mm wide
)

result = clip.union(hook)

# blend the hook root into the front plate
def junction(e):
    c = e.Center()
    return abs(c.y + 3.0) < 1e-3 and (abs(c.z + 11.0) < 1e-3 or abs(c.z + 21.0) < 1e-3)

result = result.edges(junction).fillet(1.5)