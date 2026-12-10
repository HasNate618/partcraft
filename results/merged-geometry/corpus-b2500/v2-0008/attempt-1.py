import cadquery as cq

W, H, T = 120.0, 60.0, 5.0
R = 3.0          # hook bar radius (6 mm round bar)
ARM_Y = -18.0    # height of the horizontal part of the hook
ARC_R = 8.0      # radius of the upturned tip

# ---- wall plate -------------------------------------------------
plate = cq.Workplane("XY").box(W, H, T, centered=(True, True, False))
plate = plate.edges("|Z").fillet(6.0)
plate = (plate.faces(">Z").workplane()
         .pushPoints([(-50.0, 22.0), (50.0, 22.0)])
         .hole(4.0))

# ---- three forward-facing hooks --------------------------------
result = plate
for x in (-35.0, 0.0, 35.0):
    path = (cq.Workplane("YZ", origin=(x, 0, 0))
            .moveTo(ARM_Y, 2.0)                                   # start inside the plate
            .lineTo(ARM_Y, 19.0)                                  # straight arm forward
            .threePointArc((-15.657, 24.657), (-10.0, 27.0))      # 90 deg upturn
            .lineTo(-6.0, 27.0))                                  # retention lip
    hook = (cq.Workplane("XY", origin=(x, ARM_Y, 2.0))
            .circle(R)
            .sweep(path, makeSolid=True))
    result = result.union(hook)

result = result.clean()