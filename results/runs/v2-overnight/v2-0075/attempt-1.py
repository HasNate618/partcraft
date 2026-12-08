import cadquery as cq

# Soft (silicone/rubber) conical drain plug, mm scale.
# Wedges into a standard ~35-40 mm drain; the cone compresses to seal.
tip_r = 12.0      # flat tip radius (24 mm dia) at the bottom
top_r = 20.0      # cone top radius (40 mm dia)
cone_h = 35.0     # cone height
head_r = 25.0     # pull-knob radius (50 mm dia)
head_h = 8.0      # knob height above cone top
ridge_z = 12.0    # height of toroidal seal ridge on the cone
ridge_r = 2.0     # seal ridge tube radius

# Revolved profile: flat tip -> conical body -> rounded pull knob
profile = (
    cq.Workplane("XZ")
    .moveTo(0, 0)
    .lineTo(tip_r, 0)
    .lineTo(top_r, cone_h)
    .lineTo(head_r, cone_h + 3)
    .lineTo(head_r, cone_h + head_h - 3)
    .threePointArc((head_r - 2, cone_h + head_h), (head_r - 7, cone_h + head_h))
    .lineTo(0, cone_h + head_h)
    .close()
)
body = profile.revolve(360, (0, 0, 0), (0, 0, 1))

# Toroidal seal ridge that bites into the drain wall
r_at_ridge = tip_r + (top_r - tip_r) * ridge_z / cone_h
ridge = cq.Solid.makeTorus(
    r_at_ridge - 0.5, ridge_r, cq.Vector(0, 0, ridge_z), cq.Vector(0, 0, 1)
)

result = body.union(cq.Workplane(obj=ridge))