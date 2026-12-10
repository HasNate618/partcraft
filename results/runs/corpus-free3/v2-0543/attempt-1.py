import cadquery as cq

W = 280.0      # width (X)
D = 200.0      # depth (Y)
H = 60.0       # front height of wedge
T = 5.0        # sheet thickness
BACK_L = 300.0 # back plate length along its slope
ANG = 75.0     # back plate angle from horizontal

# Base wedge: rises from front (y = -D/2) to back (y = +D/2)
# Profile in XZ... actually work in YZ plane, extrude in X.
# Bottom at z=0, front edge z=0, rear edge z=H.
wedge = (
    cq.Workplane("XZ")
    .polyline([(-D/2, 0), (D/2, 0), (D/2, H), (-D/2, 0)])
    ...
)

result = None