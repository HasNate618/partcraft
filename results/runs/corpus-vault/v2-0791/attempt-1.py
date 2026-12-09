import cadquery as cq

# ---------------------------------------------------------------
#  Set-screw shaft collar for a 10 mm rod
# ---------------------------------------------------------------
ROD_D     = 10.0    # rod it locks onto
BORE_D    = 10.3    # printed clearance bore (rod slides in)
OD        = 20.0    # collar outside diameter
HEIGHT    = 14.0    # collar height
PILOT_D   = 4.2     # M5 grub-screw tapping hole (M5 x 0.8)
CSK_D     = 6.0     # countersink diameter at screw entry
CSK_DEPTH = (CSK_D - PILOT_D) / 2.0   # 45 deg countersink depth
CHAM      = 0.8     # edge chamfers

Z_MID = HEIGHT / 2.0

# --- body: plain ring ---
collar = (
    cq.Workplane("XY")
    .circle(OD / 2.0)
    .circle(BORE_D / 2.0)
    .extrude(HEIGHT)
)

# --- chamfer top and bottom rims (OD + bore) for clean printing ---
collar = collar.faces(">Z").edges().chamfer(CHAM)
collar = collar.faces("<Z").edges().chamfer(CHAM)

# --- radial grub-screw hole: from the OD straight into the bore ---
hole = (
    cq.Workplane("YZ", origin=(0, 0, Z_MID))
    .circle(PILOT_D / 2.0)
    .extrude(OD / 2.0 + 2.0)
)
collar = collar.cut(hole)

# --- 45 deg countersink at the screw entry ---
csk = cq.Solid.makeCone(
    PILOT_D / 2.0,
    PILOT_D / 2.0 + CSK_DEPTH,
    CSK_DEPTH,
    cq.Vector(OD / 2.0 - CSK_DEPTH, 0, Z_MID),
    cq.Vector(1, 0, 0),
)
collar = collar.cut(csk)

result = collar