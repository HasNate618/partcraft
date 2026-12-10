import cadquery as cq

def blk(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY")
            .box(x1 - x0, y1 - y0, z1 - z0)
            .translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))

# base slab: bottom face sits flat on the print bed
part = blk(-40, 40, -48, 15, 0, 6)

# visor clamp jaws
part = part.union(blk(-40, 40, -15, -10.25, 6, 56))   # front jaw
part = part.union(blk(-40, 40, 10.5, 15, 6, 56))      # back jaw

# sunglasses cradle in front: lip + two end walls
part = part.union(blk(-40, 40, -48, -43, 6, 32))      # front lip
part = part.union(blk(-40, -36, -43, -15, 6, 32))     # end wall
part = part.union(blk(36, 40, -43, -15, 6, 32))       # end wall

# tapered visor slot (lead-in funnel at the mouth)
slot = (cq.Workplane("YZ")
        .polyline([(-10.25, 6), (10.25, 6), (10.25, 44),
                   (11.75, 56.5), (-11.75, 56.5), (-10.25, 44)])
        .close()
        .extrude(90)
        .translate((-45, 0, 0)))
part = part.cut(slot)

# soften the jaw tops so nothing digs into the visor fabric
part = part.faces(">Z").edges("|X").chamfer(0.8)

result = part