import cadquery as cq

# Bedside dock: 190 x 110 footprint, 95 mm tall at the back.
# Base plate 12 mm thick; three zones: phone cradle (back-left),
# watch post (back-right), earbud tray (front-right recess).

# --- base plate ---
base = cq.Workplane("XY").box(190, 110, 12, centered=(False, False, False))

# --- phone cradle block: 100 wide, 30 deep, full 95 mm height, back-left ---
cradle = (cq.Workplane("XY")
          .transformed(offset=(5, 80, 0))
          .box(100, 30, 95, centered=(False, False, False)))

# --- watch post: 62 wide, 30 deep, 48 tall standing on the base top ---
post = (cq.Workplane("XY")
        .transformed(offset=(115, 72, 12))
        .box(62, 30, 48, centered=(False, False, False)))

result = base.union(cradle).union(post)

# --- phone slot: 82 wide, 12 deep along its axis, tilted 70 deg from the base
# (i.e. 20 deg from vertical); cut into the cradle top face ---
slot = (cq.Workplane("XY")
        .box(82, 10, 24)                      # 24 long -> 12 mm below the top face
        .rotate((0, 0, 0), (1, 0, 0), 20)     # lean back 20 deg -> 70 deg from horizontal
        .translate((55, 95, 95)))             # centered on cradle top face
result = result.cut(slot)

# --- watch saddle: concave cylindrical groove R22 (fits a 44 mm watch),
# running across the 62 mm wide post top, 7 mm deep ---
saddle = (cq.Workplane("YZ")
          .circle(22)
          .extrude(70)
          .translate((110, 87, 75)))          # axis 15 mm above post top -> 7 mm deep cut
result = result.cut(saddle)

# --- earbud tray: 70 x 55 recess, 6 mm deep, front-right of the base ---
tray = (cq.Workplane("XY")
        .transformed(offset=(112, 8, 6))
        .box(70, 55, 6, centered=(False, False, False)))
result = result.cut(tray)

print(result.val().isValid())