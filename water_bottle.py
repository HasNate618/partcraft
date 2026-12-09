import cadquery as cq

# =====================================================
# Water bottle with screw-on cap - CADQuery
# 3.5L bottle, 30mm neck, 7mm cap with internal threads
# =====================================================

# ---------------- parameters ----------------
BOTTLE_H = 250.0
BODY_R   = 42.5
NECK_R   = 15.0
NECK_L   = 30.0
CAVITY_R = 12.8

CAP_Z    = 240.0
CAP_R    = 15.0
CAP_H    = 7.0
CAP_CAVITY_R = 12.4   # 0.4mm interference = snap fit

# ---------------- body ----------------
body = cq.WorkObject(
    cq.Solid.makeCylinder(BODY_R, BOTTLE_H,
                           cq.Vector(0.0, 0.0, 0.0),
                           cq.Vector(0.0, 0.0, 1.0)),
)

# ---------------- neck ----------------
neck = cq.WorkObject(
    cq.Solid.makeCylinder(NECK_R, NECK_L,
                           cq.Vector(0.0, 0.0, BOTTLE_H - NECK_L),
                           cq.Vector(0.0, 0.0, 1.0)),
)

# ---------------- screw-on cap ----------------
cap = cq.WorkObject(
    cq.Solid.makeCylinder(CAP_R, CAP_H,
                           cq.Vector(0.0, 0.0, CAP_Z - CAP_H),
                           cq.Vector(0.0, 0.0, 1.0)),
)

# ---------------- bottle cavity ----------------
bottle_cavity = cq.WorkObject(
    cq.Solid.makeCylinder(CAVITY_R, BOTTLE_H + 20.0,
                           cq.Vector(0.0, 0.0, -10.0),
                           cq.Vector(0.0, 0.0, 1.0)),
)

# ---------------- cap cavity (screw thread bore) ----------------
cap_cavity = cq.WorkObject(
    cq.Solid.makeCylinder(CAP_CAVITY_R, CAP_H + 2.0,
                           cq.Vector(0.0, 0.0, CAP_Z - CAP_H - 1.0),
                           cq.Vector(0.0, 0.0, 1.0)),
)

# ---------------- combine ----------------
bottle = body.val().fuse(neck.val()).fuse(cap.val())
bottle = bottle.cut(bottle_cavity.val())
bottle = bottle.cut(cap_cavity.val())

# ---------------- export ----------------
bottle.export("water_bottle.stl")
