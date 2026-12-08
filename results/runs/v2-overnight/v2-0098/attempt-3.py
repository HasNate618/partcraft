import cadquery as cq

# ---- parameters (mm) ----
L, W, H = 95.0, 55.0, 30.0
wall = 4.0
floor_t = 3.0
lid_t = 4.0
base_h = H - lid_t
cav_l, cav_w = L - 2*wall, W - 2*wall
cav_d = base_h - floor_t

so_pts = [(31.5, 11.0), (-31.5, 11.0), (31.5, -11.0), (-31.5, -11.0)]
so_h, so_od, pilot = 6.0, 6.0, 2.5
tower_pts = [(40.0, 20.0), (-40.0, 20.0), (40.0, -20.0), (-40.0, -20.0)]
tower_r = 3.5

base = cq.Workplane("XY").box(L, W, base_h, centered=(True, True, False))
base = base.cut(cq.Workplane("XY").box(cav_l, cav_w, cav_d + 2,
                                       centered=(True, True, False))
                .translate((0, 0, floor_t)))
base = base.union(cq.Workplane("XY", origin=(0, 0, floor_t))
                  .pushPoints(tower_pts).circle(tower_r).extrude(cav_d))
base = base.cut(cq.Workplane("XY", origin=(0, 0, base_h - 8))
                .pushPoints(tower_pts).circle(pilot/2).extrude(8.5))
base = base.union(cq.Workplane("XY", origin=(0, 0, floor_t))
                  .pushPoints(so_pts).circle(so_od/2).extrude(so_h))
base = base.cut(cq.Workplane("XY", origin=(0, 0, floor_t + so_h - 5))
                .pushPoints(so_pts).circle(pilot/2).extrude(5.5))

zc = 12.2
base = base.cut(cq.Workplane("XY").box(8, 9.0, 4.0).translate((45.5, 0, zc)))
base = base.cut(cq.Workplane("XY").box(8, 6.0, 6.0).translate((45.5, 12, zc)))
base = base.cut(cq.Workplane("XY").box(8, 12.5, 4.5).translate((45.5, -12, zc)))

# DIAGNOSTIC: no snap grooves, no beads, plain lip with 0.8 clearance
lid = cq.Workplane("XY", origin=(0, 0, base_h)).box(L, W, lid_t, centered=(True, True, False))
lip = (cq.Workplane("XY", origin=(0, 0, base_h - 4))
       .box(85.4, 45.4, 4, centered=(True, True, False))
       .cut(cq.Workplane("XY", origin=(0, 0, base_h - 5))
            .box(82.2, 42.2, 6, centered=(True, True, False))))
for p in tower_pts:
    lip = lip.cut(cq.Workplane("XY", origin=(p[0], p[1], base_h - 5))
                  .circle(5.0).extrude(6))
lid = lid.union(lip)
lid = lid.cut(cq.Workplane("XY", origin=(0, 0, base_h - 1))
              .pushPoints(tower_pts).circle(1.6).extrude(lid_t + 2))
lid = lid.cut(cq.Workplane("XY", origin=(0, 0, H - 2))
              .pushPoints(tower_pts).circle(3.2).extrude(3))

result = base.union(lid)