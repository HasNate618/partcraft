import cadquery as cq

# ---- parameters (mm) ----
L = 60.0        # length along X
W = 40.0        # width along Y
T = 12.0        # thickness along Z
HOLE_D = 6.5    # bolt clearance holes
PITCH = 20.0    # hole centres
FILLET_R = 2.0  # vertical corner fillets
CHAMFER = 1.0   # edge chamfers

# base block sitting on z=0 (flat, support-free print orientation)
block = cq.Workplane("XY").box(L, W, T, centered=(True, True, False))

# 2 mm fillets on the four vertical corners
block = block.edges("|Z").fillet(FILLET_R)

# 1 mm chamfers on the top and bottom perimeter edges
block = block.faces(">Z").edges().chamfer(CHAMFER)
block = block.faces("<Z").edges().chamfer(CHAMFER)

# three 6.5 mm through holes on 20 mm centres along the length
block = (
    block.faces(">Z").workplane()
    .pushPoints([(-PITCH, 0.0), (0.0, 0.0), (PITCH, 0.0)])
    .hole(HOLE_D)
)

result = block