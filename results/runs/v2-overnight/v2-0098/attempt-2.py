import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 95.0, 55.0, 30.0          # overall footprint and height
wall = 4.0                          # wall thickness
floor_t = 3.0                       # base floor thickness
lid_t = 4.0                         # lid plate thickness
base_h = H - lid_t                  # 26 mm base height
cav_l, cav_w = L - 2*wall, W - 2*wall   # 87 x 47 interior cavity
cav_d = base_h - floor_t            # 23 mm interior depth

# ESP32 dev board 69 x 28, mounting holes 3 mm in from edges -> 63 x 22 spacing
so_pts = [(31.5, 11.0), (-31.5, 11.0), (31.5, -11.0), (-31.5, -11.0)]
so_h, so_od, pilot = 6.0, 6.0, 2.5

# four lid-screw towers (M3, 8 mm screws) fused into the interior corners
tower_pts = [(40.0, 20.0), (-40.0, 20.0), (40.0, -20.0), (-40.0, -20.0)]
tower_r = 3.5

# ---- base ----
base = cq.Workplane("XY").box(L, W, base_h, centered=(True, True, False))
base = base.cut(cq.Workplane("XY").box(cav_l, cav_w, cav_d + 2,
                                       centered=(True, True, False))
                .translate((0, 0, floor_t)))

# corner towers up to the rim, with 2.5 mm pilot holes for M3 x 8 screws
base = base.union(cq.Workplane("XY", origin=(0, 0, floor_t))
                  .pushPoints(tower_pts).circle(tower_r).extrude(cav_d))
base = base.cut(cq.Workplane("XY", origin=(0, 0, base_h - 8))
                .pushPoints(tower_pts).circle(pilot/2).extrude(8.5))

# board standoffs, 6 mm tall, 2.5 mm pilot holes 5 mm deep
base = base.union(cq.Workplane("XY", origin=(0, 0, floor_t))
                  .pushPoints(so_pts).circle(so_od/2).extrude(so_h))
base = base.cut(cq.Workplane("XY", origin=(0, 0, floor_t + so_h - 5))
                .pushPoints(so_pts).circle(pilot/2).extrude(5.5))

# ---- cutouts on the +X short end (wall spans x 43.5..47.5) ----
zc = 12.2   # USB-C centre height: floor 3 + standoff 6 + board 1.6 + ~1.6
base = base.cut(cq.Workplane("XY").box(8, 9.0, 4.0).translate((45.5, 0, zc)))     # USB-C
base = base.cut(cq.Workplane("XY").box(8, 6.0, 6.0).translate((45.5, 12, zc)))    # reset button
base = base.cut(cq.Workplane("XY").box(8, 12.5, 4.5).translate((45.5, -12, zc)))  # 12 mm header

# snap grooves in the inner walls (receive the lid lip beads)
grooves = [
    cq.Solid.makeCylinder(0.65, 12, cq.Vector(14, 23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.65, 12, cq.Vector(-26, 23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.65, 12, cq.Vector(14, -23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.65, 12, cq.Vector(-26, -23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.65, 12, cq.Vector(-43.3, -6, 24), cq.Vector(0, 1, 0)),
]
for g in grooves:
    base = base.cut(cq.Workplane(obj=g))

# ---- lid (modelled in assembled position, z 26..30) ----
lid = cq.Workplane("XY", origin=(0, 0, base_h)).box(L, W, lid_t, centered=(True, True, False))

# locating lip, 1.6 mm wall, 4 mm deep, 0.2 mm side clearance
lip = (cq.Workplane("XY", origin=(0, 0, base_h - 4))
       .box(86.6, 46.6, 4, centered=(True, True, False))
       .cut(cq.Workplane("XY", origin=(0, 0, base_h - 5))
            .box(83.4, 43.4, 6, centered=(True, True, False))))
# clear the corner towers
for p in tower_pts:
    lip = lip.cut(cq.Workplane("XY", origin=(p[0], p[1], base_h - 5))
                  .circle(5.0).extrude(6))
lid = lid.union(lip)

# snap beads on the lip outer face (0.3 mm interference into the grooves)
beads = [
    cq.Solid.makeCylinder(0.5, 10, cq.Vector(15, 23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.5, 10, cq.Vector(-25, 23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.5, 10, cq.Vector(15, -23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.5, 10, cq.Vector(-25, -23.3, 24), cq.Vector(1, 0, 0)),
    cq.Solid.makeCylinder(0.5, 10, cq.Vector(-43.3, -5, 24), cq.Vector(0, 1, 0)),
]
for b in beads:
    lid = lid.union(cq.Workplane(obj=b))

# M3 clearance holes with counterbores for screw heads
lid = lid.cut(cq.Workplane("XY", origin=(0, 0, base_h - 1))
              .pushPoints(tower_pts).circle(1.6).extrude(lid_t + 2))
lid = lid.cut(cq.Workplane("XY", origin=(0, 0, H - 2))
              .pushPoints(tower_pts).circle(3.2).extrude(3))

result = base.union(lid)