import cadquery as cq

# ---- Shelf-edge helmet hook --------------------------------------------
# Design frame: shelf top face = Z0, shelf front face = X0, shelf at X<0 / Z<0
#   back over-lip arm sits on the shelf top   : X -15..0 , Z 0..4
#   front web hangs 20 mm down the shelf face : X 0..4   , Z 0..-20
#   forward cradle floor                      : X 4..45  , Z -16..-20
#   up-turned front lip                       : X 41..45 , Z -16..-4
# All walls 4 mm, width 40 mm, one solid.
T = 4.0          # wall thickness
W = 40.0         # width
BACK = 15.0      # reach back over the shelf top
C_END = 45.0     # forward cradle reach from shelf face
LIP_X = 41.0     # inner face of front lip
DROP = 20.0      # over-lip depth below shelf top
CRADLE_TOP = -16.0
LIP_TOP = -4.0
R = 4.0          # outer radius of the wrap-over corner (about shelf corner)

prof = (cq.Workplane("XZ")
        .moveTo(-BACK, T)
        .lineTo(0, T)                                   # top face of back arm
        .threePointArc((R * 0.70711, R * 0.70711), (R, 0))   # rounded wrap
        .lineTo(R, CRADLE_TOP)                          # web front face
        .threePointArc((22.5, CRADLE_TOP - 1.5), (LIP_X, CRADLE_TOP))  # dished cradle
        .lineTo(LIP_X, LIP_TOP)                         # lip inner face
        .lineTo(C_END, LIP_TOP)                         # lip top
        .lineTo(C_END, -DROP)                           # front face
        .lineTo(0, -DROP)                               # cradle underside
        .lineTo(0, 0)                                   # web inner face
        .lineTo(-BACK, 0)                               # back arm underside
        .close())

body = prof.extrude(W)              # extrudes from the XZ plane along -Y
body = body.translate((0, W / 2.0, 0))

# soften the two concave cradle/lip corners for the helmet to sit in
body = body.edges(cq.selectors.NearestToPointSelector((4, 0, CRADLE_TOP))).fillet(2.0)
body = body.edges(cq.selectors.NearestToPointSelector((LIP_X, 0, CRADLE_TOP))).fillet(2.0)
body = body.edges(cq.selectors.NearestToPointSelector((LIP_X, 0, LIP_TOP))).fillet(1.5)
body = body.edges(cq.selectors.NearestToPointSelector((C_END, 0, LIP_TOP))).fillet(1.5)
body = body.edges(cq.selectors.NearestToPointSelector((-BACK, 0, T))).fillet(1.5)
body = body.edges(cq.selectors.NearestToPointSelector((-BACK, 0, 0))).fillet(1.5)
body = body.edges(cq.selectors.NearestToPointSelector((C_END, 0, -DROP))).fillet(1.5)

result = body

print(result.val().isValid())
print(result.val().Volume())
print(result.val().BoundingBox())