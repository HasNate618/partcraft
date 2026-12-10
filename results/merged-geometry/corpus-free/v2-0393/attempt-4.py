import cadquery as cq

# ---------------- SADDLE (straddles the sofa arm) ----------------
GAP_T   = 62.0     # half-width of arm channel at the top  (124 mm)
GAP_B   = 56.0     # half-width at the bottom (112 mm) -> slight inward grip taper
SKIRT_H = 45.0     # how far the side skirts hang down the arm
OUTER_X = 69.0     # outer half width
DEPTH_Y = 112.0    # footprint depth along the arm
PLATE_T = 8.0      # thickness of the top plate

body = cq.Workplane("XY").box(2*OUTER_X, DEPTH_Y, SKIRT_H + PLATE_T)
body = body.translate((0, 0, (PLATE_T - SKIRT_H)/2.0))     # z in [-45, 8]
body = body.edges("|Z").fillet(8.0)

# tapered arm channel: from the plate underside (z=0) down and out
chan = (cq.Workplane("XZ")
        .polyline([(-GAP_T, 0), (GAP_T, 0),
                   (GAP_B, -SKIRT_H-20), (-GAP_B, -SKIRT_H-20)])
        .close().extrude(DEPTH_Y/2 + 5, both=True))
body = body.cut(chan)

# vertical relief slots so the side skirts can spring over the upholstery
for yy in (-28.0, 0.0, 28.0):
    for sgn in (1, -1):
        body = body.cut(cq.Workplane("XY").box(34, 4, 33)
                        .translate((sgn*66, yy, -28.5)))

# ---------------- PHONE CRADLE (built in a local frame) ----------------
# local: x = phone width, y = up the phone (y=0 at phone bottom), z = screen normal
cradle = cq.Workplane("XY").box(104, 185, 7).translate((0, 72.5, -3.5))   # back plate y -20..165

# base wedge: seat + retaining lip, steep self-supporting underside
wedge = (cq.Workplane("YZ")
         .polyline([(-4,-20), (12,-20), (19,4), (19,14), (13,14), (13,0), (-4,0)])
         .close().extrude(70, both=True))
wedge = wedge.intersect(cq.Workplane("XY").box(104, 400, 400))
cradle = cradle.union(wedge)

# side guide walls
for sgn in (1, -1):
    cradle = cradle.union(cq.Workplane("XY").box(8, 18, 17).translate((sgn*48, 9, 6.5)))

# charging cable notch through the retaining lip
cradle = cradle.cut(cq.Workplane("XY").box(18, 16, 10).translate((0, 9, 16)))

# ---------------- ORIENT THE CRADLE ----------------
# phone faces -X (toward the seat), leaning back 12 deg, screen tipped up
cradle = cradle.rotate((0,0,0), (1,0,0),  90)
cradle = cradle.rotate((0,0,0), (0,0,1), -90)
cradle = cradle.rotate((0,0,0), (0,1,0),  12)
cradle = cradle.translate((-5, 0, 23))

result = body.union(cradle)
print("solids:", result.solids().size())