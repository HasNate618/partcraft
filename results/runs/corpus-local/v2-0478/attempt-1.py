import cadquery as cq

T = 6.0        # base & upright thickness
H = 150.0      # overall height (Z)
D = 130.0      # overall depth (X)
W = 130.0      # overall width (Y)
LIP_H = 15.0   # front retaining lip height above base top
GL = 20.0      # gusset leg length
GT = 12.0      # gusset rib thickness

# base plate: X 0..130, Y 0..130, Z 0..6
base = cq.Workplane("XY").box(D, W, T, centered=False)

# upright at the back: X 0..6, Z 0..150
wall = cq.Workplane("XY").box(T, W, H, centered=False)

# front retaining lip: X 124..130, Z 0..21 (15 mm above the base top)
lip = (cq.Workplane("XY").box(T, W, T + LIP_H, centered=False)
       .translate((D - T, 0, 0)))

# triangular gusset rib in the base/upright corner, centred in Y
gusset = (cq.Workplane("XZ")
          .moveTo(T, T)
          .lineTo(T + GL, T)
          .lineTo(T, T + GL)
          .close()
          .extrude(GT)
          .translate((0, (W + GT) / 2.0, 0)))

body = base.union(wall).union(lip).union(gusset)
solid = body.val()

result = body
for rad in (4.0, 3.8, 3.5, 3.2, 3.0, 2.9, 2.5, 2.0):
    try:
        result = cq.Workplane("XY").add(solid).fillet(rad, solid.Edges())
        print("fillet radius used:", rad)
        break
    except Exception as e:
        continue