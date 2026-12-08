import cadquery as cq

# Stackable desk caddy module: 70x70 footprint, 40 tall, 3 mm walls,
# 22 mm cable pass-through in the base, dovetail stacking rails/grooves,
# 1 mm inward lip near the top edge so a lid drops in flush.
OUT = 70.0
H = 40.0
WALL = 3.0
BASE = 3.0
RAIL_H = 2.0          # dovetail rail height
GROOVE_D = 2.2        # mating groove depth in the bottom face

def make_module():
    m = cq.Workplane("XY").box(OUT, OUT, H, centered=(True, True, False))
    # open-top cavity, 3 mm floor
    m = m.cut(cq.Workplane("XY")
              .box(OUT - 2*WALL, OUT - 2*WALL, H, centered=(True, True, False))
              .translate((0, 0, BASE)))
    # 1 mm lid lip: ring protruding 1 mm inward, ledge top at z = H-2,
    # so a 62x62x2 lid drops in and finishes flush with the rim.
    # Outer size oversize by 0.4 so it interpenetrates the wall for a clean fuse.
    lip = (cq.Workplane("XY")
           .box(OUT - 2*WALL + 0.4, OUT - 2*WALL + 0.4, 1.0, centered=(True, True, False))
           .cut(cq.Workplane("XY")
                .box(OUT - 2*WALL - 2, OUT - 2*WALL - 2, 1.4, centered=(True, True, False))
                .translate((0, 0, -0.2))))
    m = m.union(lip.translate((0, 0, H - 3.0)))
    # 22 mm cable pass-through centred in the base
    m = m.cut(cq.Workplane("XY").circle(11.0).extrude(BASE + 1.0).translate((0, 0, -0.5)))
    # dovetail rail (trapezoid, wider at top) along the top of each wall;
    # base sunk 0.3 mm into the wall so the fuse is volumetric
    yc = -(OUT / 2 - WALL / 2)  # wall centreline at -33.5
    rail = (cq.Workplane("YZ")
            .polyline([(yc - 1.24, H - 0.3), (yc + 1.24, H - 0.3),
                       (yc + 1.7, H + RAIL_H), (yc - 1.7, H + RAIL_H)])
            .close().extrude(OUT).translate((-OUT / 2, 0, 0)))
    # matching dovetail groove in the bottom face, 0.1-0.2 mm clearance
    groove = (cq.Workplane("YZ")
              .polyline([(yc - 1.4, -1.0), (yc + 1.4, -1.0), (yc + 1.4, 0.0),
                         (yc + 1.8, GROOVE_D), (yc - 1.8, GROOVE_D), (yc - 1.4, 0.0)])
              .close().extrude(OUT).translate((-OUT / 2, 0, 0)))
    for a in (0, 90, 180, 270):
        m = m.union(rail.rotate((0, 0, 0), (0, 0, 1), a))
        m = m.cut(groove.rotate((0, 0, 0), (0, 0, 1), a))
    return m

mod = make_module()
# second module stacked on top, sunk 0.1 mm so the union is one solid
mod2 = mod.translate((0, 0, H - 0.1))
result = mod.union(mod2)