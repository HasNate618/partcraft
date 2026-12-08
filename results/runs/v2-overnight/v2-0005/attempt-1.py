import cadquery as cq
import math

# Stackable textured coaster
# Body: 100 mm dia, 6 mm thick disc
# Stacking: annular groove in bottom face + matching annular ridge on top face
# Texture: grid of small raised posts on the top face so condensation
#          sits on the posts instead of pooling in a flat film.

R = 50.0          # coaster radius (100 mm dia)
H = 6.0           # body thickness

# Stacking ring geometry
groove_or, groove_ir = 46.0, 42.0   # bottom groove: outer/inner radius
groove_d = 2.0                      # groove depth
ridge_or, ridge_ir = 45.8, 42.2     # top ridge: 0.2 mm clearance per side
ridge_h = 1.8                       # ridge height (< groove depth so flat faces meet when stacked)

# Main disc with chamfered edges
body = cq.Workplane("XY").circle(R).extrude(H)
body = body.edges("%CIRCLE").chamfer(0.6)

# Annular stacking groove cut into the bottom face
groove = cq.Workplane("XY").circle(groove_or).circle(groove_ir).extrude(groove_d)
body = body.cut(groove)

# Matching annular ridge on the top face
ridge = (
    cq.Workplane("XY", origin=(0, 0, H))
    .circle(ridge_or).circle(ridge_ir)
    .extrude(ridge_h)
)
body = body.union(ridge)

# Texture: grid of small posts inside the ridge (radius < 40 mm)
spacing = 6.0
post_r = 1.4
post_h = 0.6
limit = 39.0
pts = []
n = int(limit / spacing)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        x = i * spacing
        y = j * spacing
        if math.hypot(x, y) <= limit:
            pts.append((x, y))

posts = (
    cq.Workplane("XY", origin=(0, 0, H))
    .pushPoints(pts)
    .circle(post_r)
    .extrude(post_h)
)

result = body.union(posts)