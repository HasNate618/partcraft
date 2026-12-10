import cadquery as cq

PT = 6.0
PW = 84.0
PH = 104.0
PCY = -6.0
ARM_X = 16.0
SPLAY = 12.0
BALL_R = 10.0

# ---------------- wall plate ----------------
plate = (cq.Workplane("XY")
         .center(0, PCY)
         .rect(PW, PH)
         .extrude(PT)
         .edges("|Z").fillet(16.0)
         .faces(">Z").edges().fillet(2.0))

plate = (plate.faces(">Z").workplane()
         .pushPoints([(0.0, -34.0), (0.0, 30.0)])
         .cskHole(4.6, 9.2, 90))

# ---------------- one arm, built at X = 0 ----------------
# path lies in the YZ plane: local x -> global Y (up the wall), local y -> global Z (out of wall)
prof = cq.Workplane("XY", origin=(0, 0, 2)).circle(6.5)
path = (cq.Workplane("YZ").moveTo(0, 2)
        .spline([(0.3, 14), (2.5, 30), (7, 44), (14, 55), (20, 62.2)],
                includeCurrent=True))
arm = prof.sweep(path)

# flare where the arm grows out of the plate
flare = (cq.Workplane("XY", origin=(0, 0, 6)).circle(10.0)
         .workplane(offset=10).circle(6.5).loft())

# retention ball at the tip
ball = cq.Workplane("XY", origin=(0, 22.5, 65.3)).sphere(BALL_R)

arm = arm.union(flare).union(ball)

right = arm.rotate((0, 0, 0), (0, 0, 1), -SPLAY).translate((ARM_X, 0, 0))
left = arm.rotate((0, 0, 0), (0, 0, 1), SPLAY).translate((-ARM_X, 0, 0))

result = plate.union(right).union(left).clean()