import cadquery as cq

# ---- dish body: closed cross-section revolved about the Z axis ----
# local x = radius, local y = height
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(40, 0)                       # flat foot (prints on the bed)
    .lineTo(45, 16)                      # gently flared outer wall
    .lineTo(45, 19)                      # rim outer wall
    .threePointArc((43, 21), (41, 19))   # rounded rim, 4 mm wide
    .spline([(40.5, 13.0), (38.0, 7.5), (31.0, 6.0)], includeCurrent=True)  # inner bowl
    .lineTo(0, 6)                        # interior floor (6 mm thick)
    .close()
)
dish = profile.revolve(360, (0, 0, 0), (0, 0, 1)).val()

# ---- central tapered post so rings can be slipped on ----
cone = cq.Solid.makeCone(10.0, 5.5, 31.0, pnt=cq.Vector(0, 0, 4.0), dir=cq.Vector(0, 0, 1))
cap = cq.Solid.makeSphere(5.5, pnt=cq.Vector(0, 0, 35.0))
post = cone.fuse(cap)

result = dish.fuse(post).clean()