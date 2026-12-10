import cadquery as cq
import math

# ---- Towel-grip clip for a 22 mm oven door handle bar ----
Ri = 11.4          # bore radius (22.8 mm bore -> grips a 22 mm bar)
Ro = 14.6          # outer radius (3.2 mm wall)
H = 20.0           # axial length along the handle
half_gap = 60.0    # mouth half-angle -> 240 deg of wrap (snap-on, still retains)
lead = 1.4         # mouth lead-in chamfer

a = math.radians(half_gap)
d = math.degrees(lead / Ri)          # arc angle eaten by the chamfer
ar = math.radians(half_gap - d)

pA0 = (Ri * math.cos(ar), Ri * math.sin(ar))          # inner arc start (+side)
pA1 = (Ri * math.cos(-ar), Ri * math.sin(-ar))        # inner arc end (-side)
pB0 = ((Ri + lead) * math.cos(a), (Ri + lead) * math.sin(a))
pB1 = ((Ri + lead) * math.cos(-a), (Ri + lead) * math.sin(-a))
pO0 = (Ro * math.cos(a), Ro * math.sin(a))
pO1 = (Ro * math.cos(-a), Ro * math.sin(-a))
back_in = (-Ri, 0.0)
back_out = (-Ro, 0.0)

# ---- C-shaped cross section (mouth opens toward +X) ----
sk = (
    cq.Workplane("XY")
    .moveTo(*pA0)
    .threePointArc(back_in, pA1)      # inner bore arc
    .lineTo(*pB1)                     # lead-in bevel
    .lineTo(*pO1)                     # radial end face (lower tip)
    .threePointArc(back_out, pO0)     # outer arc
    .lineTo(*pB0)                     # radial end face (upper tip)
    .close()                          # lead-in bevel back to inner arc
)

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