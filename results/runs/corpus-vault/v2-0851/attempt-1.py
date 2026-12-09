import cadquery as cq

SIDE = 30.0      # outer square footprint
HEIGHT = 20.0    # spacer height
BORE_D = 8.2     # central through bore (motor shaft / pilot clearance)
HOLE_D = 4.5     # corner bolt holes
PITCH = 20.0     # corner hole centre spacing (square pattern)
FILLET_R = 2.0   # fillet radius on the outer vertical edges

# Solid square block, standing on the XY plane
spacer = cq.Workplane("XY").rect(SIDE, SIDE).extrude(HEIGHT)

# 2 mm fillets on the four outer vertical corner edges
spacer = spacer.edges("|Z").fillet(FILLET_R)

# Central 8.2 mm bore, through all
spacer = spacer.faces(">Z").workplane().hole(BORE_D)

# Four 4.5 mm corner holes on a 20 mm square pattern, through all
half = PITCH / 2.0
spacer = (
    spacer.faces(">Z").workplane()
    .pushPoints([(half, half), (-half, half), (-half, -half), (half, -half)])
    .hole(HOLE_D)
)

result = spacer