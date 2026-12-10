import cadquery as cq

# ------------------------------------------------------------------
# Bedside watch rest
#   * smooth lofted "pebble" body: wide elliptical foot -> narrow top
#   * flat bottom (prints on the bed, no supports)
#   * shallow spherical dish on top so the watch case nests instead
#     of sliding off, and the strap loop drapes around the body
# ------------------------------------------------------------------

# loft sections: (z step from previous, x semi-axis, y semi-axis)
sections = [
    (0.0, 46.0, 30.0),   # z = 0   foot, 92 x 60
    (6.0, 44.0, 29.0),   # z = 6   near-vertical plinth
    (7.0, 38.0, 25.5),   # z = 13
    (7.0, 34.0, 22.0),   # z = 20
    (6.0, 32.0, 20.0),   # z = 26  top, 64 x 40
]

wp = cq.Workplane("XY").ellipse(sections[0][1], sections[0][2])
for dz, a, b in sections[1:]:
    wp = wp.workplane(offset=dz).ellipse(a, b)

stand = wp.loft()

TOP_Z = 26.0

# crisp bottom edge (chamfer prints as a 45 deg overhang)
stand = stand.edges("<Z").chamfer(1.2)

# soft, comfortable rounded top shoulder
stand = stand.faces(">Z").edges().fillet(5.0)

# shallow dished nest for the watch case
DISH_R = 55.0
DISH_D = 1.5
dish = cq.Workplane("XY").workplane(offset=TOP_Z - DISH_D + DISH_R).sphere(DISH_R)
stand = stand.cut(dish)

result = stand