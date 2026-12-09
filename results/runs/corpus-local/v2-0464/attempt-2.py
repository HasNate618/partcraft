import cadquery as cq

W, H, T, R = 350.0, 250.0, 6.0, 4.0


def blk(x0, y0, z0, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x0, y0, z0))


class UpperEdges(cq.selectors.Selector):
    """Edges standing above the top face of the base plate (z = T)."""

    def __init__(self, zmin, margin=0.5):
        super().__init__()
        self.zmin = zmin
        self.margin = margin

    def filter(self, objectList):
        keep = []
        for o in objectList:
            bb = o.BoundingBox()
            if bb.zmin > self.zmin + self.margin and bb.zmax > self.zmin + self.margin:
                keep.append(o)
        return keep


solid = (
    blk(0, 0, 0, W, H, T)                      # 350 x 250 x 6 face plate
    .union(blk(0, 0, T, W, 15, 30))            # bottom ledge 30 deep x 15 tall
    .union(blk(0, H - 15, T, W, 15, 20))       # top lip 20 deep x 15 tall
    .union(blk(0, 0, T, 5, 40, 40))            # left arm 5 thick x 40 long
    .union(blk(W - 5, 0, T, 5, 40, 40))        # right arm
    .union(blk(5, 0, T, 12, 40, 12))           # left lip 12 wide x 12 tall
    .union(blk(W - 17, 0, T, 12, 40, 12))      # right lip
)

result = solid.edges(UpperEdges(T)).fillet(R).val()