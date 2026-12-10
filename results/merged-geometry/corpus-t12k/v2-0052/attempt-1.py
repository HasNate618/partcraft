import cadquery as cq

W = 18.0   # width  (Y)
L = 90.0   # length (X)
H = 10.0   # thickness (Z)


def blk(x0, x1, z0, z1, y0=-W / 2.0, y1=W / 2.0):
    """Axis aligned block given by min/max in X and Z, full width in Y."""
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


parts = []

# --- living hinge spine: a 2 mm thick wall joining both arms at the fold end
parts.append(blk(0.0, 2.0, 0.0, 10.0))

# --- lower gripping arm (jaws live at the far end from the hinge)
parts.append(blk(1.0, 88.5, 0.0, 3.0))

# --- upper arm
parts.append(blk(1.0, 90.0, 7.0, 10.0))

# --- snap-lock hook: end wall that folds over the lower jaw tip
parts.append(blk(87.5, 90.0, 3.4, 10.0))
# --- catch lip that traps the lower jaw tip (0.4 mm snap clearance)
parts.append(blk(84.0, 88.0, 3.4, 4.4))

# --- 3 mm teeth: interlocking comb on both jaws, 1.6 wide, 4 mm pitch
for x in (58.0, 62.0, 66.0, 70.0, 74.0, 78.0):
    parts.append(blk(x, x + 1.6, 2.5, 6.0))     # up from lower jaw
for x in (60.0, 64.0, 68.0, 72.0, 76.0):
    parts.append(blk(x, x + 1.6, 4.0, 7.5))     # down from upper arm

fused = parts[0]
for p in parts[1:]:
    fused = fused.fuse(p)
fused = fused.clean()

solids = fused.Solids()
assert len(solids) == 1, "expected a single solid, got %d" % len(solids)
result = solids[0]