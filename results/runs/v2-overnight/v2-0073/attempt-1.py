import cadquery as cq
import math

# Three-spoke handwheel for a drill-press quill handle
# Overall diameter ~90 mm, hub ~22 mm dia x 18 mm tall, 8 mm bore for the quill stem.

hub_r = 11.0      # hub outer radius
hub_h = 18.0      # hub height
bore_r = 4.0      # 8 mm bore for quill stem
spoke_len = 38.0  # hub centre to grip centre
grip_r = 7.0      # ball grip radius

# --- hub with chamfered ends ---
hub = (
    cq.Workplane("XY")
    .circle(hub_r)
    .extrude(hub_h / 2.0, both=True)
    .edges("%CIRCLE")
    .chamfer(1.2)
)

# --- one tapered spoke along +X, from inside the hub out to the grip ---
spoke = cq.Workplane(
    obj=cq.Solid.makeCone(
        5.0, 3.5, spoke_len, cq.Vector(0, 0, 0), cq.Vector(1, 0, 0)
    )
)

# small collar where the spoke meets the ball grip
collar = cq.Workplane(
    obj=cq.Solid.makeCylinder(
        4.2, 4.0, cq.Vector(spoke_len - 6.0, 0, 0), cq.Vector(1, 0, 0)
    )
)

# ball grip at the spoke end
grip = cq.Workplane(obj=cq.Solid.makeSphere(grip_r, cq.Vector(spoke_len, 0, 0), angleDegrees1=-90))

arm = hub.union(spoke).union(collar).union(grip)

# --- two more arms at 120 and 240 degrees ---
result = arm
for ang in (120, 240):
    result = result.union(arm.rotate((0, 0, 0), (0, 0, 1), ang))

# --- through bore for the quill stem ---
result = result.cut(
    cq.Workplane("XY").workplane(offset=-hub_h).circle(bore_r).extrude(2 * hub_h)
)

# --- radial set-screw hole (M4 tap size) through hub wall into bore ---
result = result.cut(
    cq.Workplane(
        obj=cq.Solid.makeCylinder(
            2.0, hub_r + 2.0, cq.Vector(0, 0, 0), cq.Vector(0, 1, 0)
        )
    )
)

# --- small decorative dome on top of the hub (spindle nut cap) ---
dome = cq.Workplane(
    obj=cq.Solid.makeSphere(6.0, cq.Vector(0, 0, hub_h / 2.0), angleDegrees1=0)
)
result = result.union(dome)

result = result.clean()