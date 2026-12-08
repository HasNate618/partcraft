import cadquery as cq

# Square-to-round fan adapter: 120 mm case fan face -> tapered spigot for a
# 38 mm ID shop-vac hose. All dimensions in mm.

# --- Parameters ---
fan_size = 120.0          # square mounting face, 120 mm fan
flange_t = 5.0            # flange thickness
corner_r = 8.0            # rounded corners on the square flange
hole_d = 4.5              # mounting hole diameter (M4 clearance)
hole_pitch = 105.0        # standard 120 mm fan hole spacing (square pattern)

spigot_len = 65.0         # length of the tapered spigot above the flange face
base_od = 100.0           # spigot outer diameter where it meets the flange
tip_od = 37.0             # spigot outer diameter at the tip (slides into 38 mm hose)
wall = 2.5                # wall thickness of the tapered tube

barb_z = 55.0             # hose-retention barb position along the spigot
barb_od = 41.0            # barb crest diameter (hose stretches over it)
barb_len = 6.0            # axial length of the barb taper

# --- Square flange with rounded corners ---
flange = (
    cq.Workplane("XY")
    .box(fan_size, fan_size, flange_t, centered=(True, True, False))
    .edges("|Z")
    .fillet(corner_r)
)

# --- Tapered spigot (ruled loft = straight cone), starts at z=0 to merge with flange ---
spigot = (
    cq.Workplane("XY")
    .circle(base_od / 2)
    .workplane(offset=spigot_len)
    .circle(tip_od / 2)
    .loft(ruled=True)
)

# --- Barb ring near the tip to grip the hose ---
barb = (
    cq.Workplane("XY", origin=(0, 0, barb_z))
    .circle(barb_od / 2)
    .workplane(offset=barb_len)
    .circle(tip_od / 2)
    .loft(ruled=True)
)

# --- Air bore: same taper as the spigot, cut through everything ---
bore = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .circle(base_od / 2 - wall + 0.5)
    .workplane(offset=spigot_len + 2)
    .circle(tip_od / 2 - wall - 0.5)
    .loft(ruled=True)
)

# --- Fan mounting holes ---
h = hole_pitch / 2
holes = (
    cq.Workplane("XY", origin=(0, 0, -1))
    .pushPoints([(h, h), (-h, h), (h, -h), (-h, -h)])
    .circle(hole_d / 2)
    .extrude(flange_t + 2)
)

result = flange.union(spigot).union(barb).cut(bore).cut(holes)