import cadquery as cq

# Cookbook stand - hollow A-frame wedge with an integral front lip.
# Build frame: X = depth (0 back .. 165 front), Y = width, Z = up.
W = 235.0          # overall width
T = 8.0            # wall / base / back-board thickness
DEPTH = 165.0      # depth of base
H = 200.0          # height of the slanted back board

# --- outer side profile (X,Z) ---
# base -> front lip -> board face (62 deg from horizontal) -> back
outer_pts = [(0, 0), (DEPTH, 0), (DEPTH, 30), (150, 30), (150, 8), (48, H), (0, 174.5)]

# --- hollow core (walls 8 mm, open above the lip) ---
cav_pts = [(8, 8), (140.9, 8), (44.6, 189.1), (8, 169.7)]

outer = cq.Workplane("XZ").polyline(outer_pts).close().extrude(W / 2, both=True)
cav = cq.Workplane("XZ").polyline(cav_pts).close().extrude((W - 2 * T) / 2, both=True)
stand = outer.cut(cav)

# soften the two front vertical corners of the lip
stand = (
    stand.edges("|Z")
    .edges(cq.selectors.BoxSelector((DEPTH - 0.6, -W, -5), (DEPTH + 0.6, W, 35)))
    .fillet(10.0)
)

# ease the bottom perimeter (first-layer / elephant-foot control)
stand = stand.faces("<Z").edges().chamfer(1.5)

# round the top edge of the back board
stand = stand.edges(cq.selectors.NearestToPointSelector((48.0, 0.0, H))).fillet(6.0)

# shallow recesses underneath for stick-on rubber feet
foot = cq.Workplane("XY").circle(9.0).extrude(2.0)
for x in (30.0, 132.0):
    for y in (-92.0, 92.0):
        stand = stand.cut(foot.translate((x, y, 0)))

# lay the part on the bed footprint 235 x 165 x 200
result = stand.rotate((0, 0, 0), (0, 0, 1), 90).translate((0, 0, 0))