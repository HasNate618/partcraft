import cadquery as cq

# DIN rail clip for TS35 top-hat rail (35 x 7.5 mm, 1 mm steel)
# + front slot to capture the bottom flange of a small plastic enclosure.
# Print in PETG/PLA, profile face on the bed (extrusion axis = vertical).

W = 20.0          # clip width along rail axis (mm)

def box(x0, x1, z0, z1):
    """Rectangular prism of the rail-cross-section profile, extruded along Y."""
    return (cq.Workplane("XY")
            .box(x1 - x0, W, z1 - z0, centered=False)
            .translate((x0, 0, z0)))

def tri(p1, p2, p3):
    """Triangular prism (lead-in chamfer) in the XZ profile, extruded along Y."""
    return (cq.Workplane("XZ")
            .polyline([p1, p2, p3]).close()
            .extrude(-W))

# ---- rail-side geometry (cavity opens toward -Z, rail snaps in along +Z) ----
back = box(-20, 20, 8.5, 11)          # back wall, inner face at Z=8.5
lw   = box(-20, -18, -0.5, 8.5)       # fixed side wall (left)
arm  = box(18, 19.5, -0.5, 9.5)       # flexible snap arm (right), 1.5 thick
llip = box(-18.5, -15.5, 0, 1.5)      # fixed hook lip, 2.5 mm catch
rlip = box(15.5, 18.5, 0, 1.5)        # hook lip on the flexible arm

# ---- enclosure-side geometry ----
plate = box(-22, 22, -3, 0)           # front plate, 44 x 20 x 3
rib1  = box(-4.7, -1.7, -9, -2.5)     # slot ribs, 3.4 mm slot for ~3 mm wall
rib2  = box(1.7, 4.7, -9, -2.5)

# ---- lead-in chamfers ----
cuts = [
    tri((-15.5, 1.5), (-17.5, 1.5), (-17.5, 0.9)),   # left lip ramp
    tri((15.5, 1.5), (17.5, 1.5), (17.5, 0.9)),      # arm lip ramp
    tri((-4.7, -9), (-4.7, -8), (-3.7, -9)),         # rib1 outer tip
    tri((-1.7, -9), (-1.7, -8), (-2.7, -9)),         # rib1 inner tip
    tri((1.7, -9), (1.7, -8), (2.7, -9)),            # rib2 inner tip
    tri((4.7, -9), (4.7, -8), (3.7, -9)),            # rib2 outer tip
]

result = back
for s in [lw, arm, llip, rlip, plate, rib1, rib2]:
    result = result.union(s)
for c in cuts:
    result = result.cut(c)