import cadquery as cq

# Gusseted L bracket for screwing to a desk side to hold a shelf.
# All dimensions in mm.
W = 60.0    # bracket width (along desk edge)
H = 90.0    # vertical plate height (against desk side)
L = 70.0    # horizontal plate length (under shelf)
T = 5.0     # plate thickness
G = 6.0     # gusset rib thickness
GD = 45.0   # gusset leg up the vertical plate
GL = 50.0   # gusset leg along the horizontal plate
HD = 4.5    # screw clearance hole diameter (M4 flat-head screws)
CD = 9.0    # countersink head diameter (90 deg)
CDH = (CD - HD) / 2.0  # countersink depth for 90 deg

# L-shaped body: vertical plate + horizontal plate
vert = cq.Workplane("XY").box(T, W, H, centered=False)
horiz = cq.Workplane("XY").box(L, W, T, centered=False)
body = vert.union(horiz)

# Two triangular gusset ribs in the inner corner, at the side edges
gusset = (
    cq.Workplane("XZ")
    .polyline([(T, T), (T, T + GD), (T + GL, T)])
    .close()
    .extrude(-G)  # extrudes toward +Y, y in [0, G]
)
body = body.union(gusset).union(gusset.translate((0, W - G, 0)))

# Screw holes through the vertical plate (heads on outer face x = T),
# single column centred, going into the desk side
for z in (15.0, 45.0, 75.0):
    body = body.cut(
        cq.Workplane(obj=cq.Solid.makeCylinder(
            HD / 2.0, T + 2, cq.Vector(-1, W / 2, z), cq.Vector(1, 0, 0)))
    )
    body = body.cut(
        cq.Workplane(obj=cq.Solid.makeCone(
            HD / 2.0, CD / 2.0, CDH,
            cq.Vector(T - CDH, W / 2, z), cq.Vector(1, 0, 0)))
    )

# Screw holes through the horizontal plate (heads on top face z = T),
# four holes to fix the shelf down
for x in (25.0, 55.0):
    for y in (15.0, 45.0):
        body = body.cut(
            cq.Workplane(obj=cq.Solid.makeCylinder(
                HD / 2.0, T + 2, cq.Vector(x, y, -1), cq.Vector(0, 0, 1)))
        )
        body = body.cut(
            cq.Workplane(obj=cq.Solid.makeCone(
                HD / 2.0, CD / 2.0, CDH,
                cq.Vector(x, y, T - CDH), cq.Vector(0, 0, 1)))
        )

result = body