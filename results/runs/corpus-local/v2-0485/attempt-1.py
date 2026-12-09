import cadquery as cq
from math import radians

TH = 12.0     # backward lean of the console, degrees
Z0 = 8.0      # base plate thickness / top surface height

# ---- everything below is modelled in the CONSOLE frame -------------------
# console upright: bottom face on z=0, back face on y=0, thickness 13.9 in +y
def cf(obj):
    """console frame -> world: lean back 12 deg, then lift onto base plate"""
    return obj.rotate((0, 0, 0), (1, 0, 0), TH).translate((0, 0, Z0))

# back support wall (8mm thick, 200 wide, up the back of the console)
backrest = (cq.Workplane("XY")
            .box(200, 10, 130, centered=(True, True, False))
            .edges(">Z").fillet(4)
            .translate((0, -5, -30)))

# seat pad - fills the wedge under the console's bottom face
seat = (cq.Workplane("XY")
        .box(200, 25.5, 30, centered=(True, True, False))
        .translate((0, 2.25, -30)))            # y -10.5 .. 15.0

# front retaining lip (stops the console sliding forward down the 12deg ramp)
lip = (cq.Workplane("XY")
       .box(200, 10, 41, centered=(True, True, False))
       .edges(">Z").fillet(3)
       .translate((0, 19.5, -30)))             # y 14.5 .. 24.5, 0.6 gap to console

cradle = backrest.union(seat).union(lip)

# cable / USB-C pass-through slot down the centre
slot = (cq.Workplane("XY")
        .box(44, 16, 61.5, centered=(True, True, False))
        .translate((0, 6.0, -60)))             # y -2 .. 14, z -60 .. 1.5

cradle_w = cf(cradle)
slot_w = cf(slot)

# trim the deep skirts flush with the base plate top (1mm overlap for a clean union)
trim = cq.Workplane("XY").box(800, 800, 300).translate((0, 0, 7.0 - 150))
cradle_w = cradle_w.cut(trim)

# ---- base plate ---------------------------------------------------------
base = (cq.Workplane("XY")
        .box(200, 72, 8, centered=(True, True, False))
        .edges("|Z").fillet(10))

result = base.union(cradle_w).cut(slot_w)