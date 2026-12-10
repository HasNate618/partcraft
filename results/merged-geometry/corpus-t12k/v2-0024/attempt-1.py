import cadquery as cq
import math

# ---- Towel-grip clip for a 22 mm oven door handle bar ----
Ri = 11.4          # bore radius (22.8 mm bore -> grips a 22 mm bar)
Ro = 14.6          # outer radius (3.2 mm wall)
H = 20.0           # axial length along the handle
half_gap = 60.0    # mouth half-angle -> 240 deg of wrap (snap-on, still retains)

a = math.radians(half_gap)
p_in0 = (Ri * math.cos(a), Ri * math.sin(a))
p_in1 = (Ri * math.cos(-a), Ri * math.sin(-a))
p_out0 = (Ro * math.cos(a), Ro * math.sin(a))
p_out1 = (Ro * math.cos(-a), Ro * math.sin(-a))
back_in = (-Ri, 0.0)
back_out = (-Ro, 0.0)

# ---- C-shaped cross section (mouth opens toward +X) ----
sk = (
    cq.Workplane("XY")
    .moveTo(*p_in0)
    .threePointArc(back_in, p_in1)      # inner bore arc
    .lineTo(*p_out1)                    # radial end face (lower tip)
    .threePointArc(back_out, p_out0)    # outer arc
    .close()                            # radial end face (upper tip)
)

# 45 deg lead-in chamfers on the two inner mouth corners (snap-on ramp)
sk = sk.vertices(cq.selectors.NearestToPointSelector((p_in0[0], p_in0[1], 0.0))).chamfer(1.4)
sk = sk.vertices(cq.selectors.NearestToPointSelector((p_in1[0], p_in1[1], 0.0))).chamfer(1.4)

ring = sk.extrude(H)

# ---- grip ribs on the inner surface (bite into the towel fabric) ----
for ang in (-40.0, -20.0, 0.0, 20.0, 40.0):
    tooth = (
        cq.Workplane("XY")
        .box(1.0, 1.6, 16.0)
        .translate((Ri, 0.0, H / 2.0))
        .rotate((0, 0, 0), (0, 0, 1), 180.0 + ang)
    )
    ring = ring.union(tooth)

# ---- soften the top and bottom rims so it is comfortable and prints clean ----
ring = ring.edges(">Z").chamfer(0.8)
ring = ring.edges("<Z").chamfer(0.8)

result = ring