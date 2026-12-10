import cadquery as cq

# ---- parameters (mm) ----
W, D, H = 130.0, 90.0, 150.0      # outer width, depth, body height
t = 2.5                            # wall thickness
ft = 3.0                           # floor thickness
lip_h = 60.0                       # front lip height
flange_h = 20.0                    # mounting flange above back wall
screw_d = 4.0                      # mounting hole diameter
screw_spacing = 100.0              # hole spacing
drain_d = 8.0                      # drain hole diameter
drain_xs = (-40.0, 0.0, 40.0)      # drain hole x positions
drain_y = 40.0                     # drain hole y position

# ---- outer body: back face at y=0, floor at z=0 ----
body = cq.Workplane("XY").box(W, D, H, centered=(True, False, False))

# ---- inner cavity (open top) ----
cavity = (cq.Workplane("XY")
          .box(W - 2*t, D - 2*t, H + 1, centered=(True, False, False))
          .translate((0, t, ft)))

# ---- remove front wall above the 60 mm lip (between the side walls) ----
front_open = (cq.Workplane("XY")
              .box(W - 2*t, t + 2, H + 2, centered=(True, False, False))
              .translate((0, D - t, lip_h)))

# ---- back mounting flange, 20 mm tall, flush with wall side ----
flange = (cq.Workplane("XY")
          .box(W, t, flange_h, centered=(True, False, False))
          .translate((0, 0, H)))

part = body.cut(cavity).cut(front_open).union(flange)

# ---- two 4 mm mounting holes through the flange, 100 mm apart ----
for x in (-screw_spacing/2, screw_spacing/2):
    part = part.cut(cq.Solid.makeCylinder(screw_d/2, t + 6,
                                          cq.Vector(x, -3, H + flange_h/2),
                                          cq.Vector(0, 1, 0)))

# ---- three 8 mm drain holes in the floor ----
for x in drain_xs:
    part = part.cut(cq.Solid.makeCylinder(drain_d/2, ft + 6,
                                          cq.Vector(x, drain_y, -3),
                                          cq.Vector(0, 0, 1)))

result = part