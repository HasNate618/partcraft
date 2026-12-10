import cadquery as cq

profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(40, 0)
    .lineTo(45, 16)
    .lineTo(45, 19)
    .threePointArc((43, 21), (41, 19))
    .spline([(40.5, 13.0), (38.0, 7.5), (31.0, 6.0)], includeCurrent=True)
    .lineTo(0, 6)
    .close()
)
print("wire closed:", profile.val().IsClosed())
dish = profile.revolve(360, (0, 0, 0), (0, 0, 1))
print("solids:", len(dish.solids().vals()), "shells:", len(dish.shells().vals()), "faces:", len(dish.faces().vals()))
result = dish