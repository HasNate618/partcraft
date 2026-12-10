import cadquery as cq

# ---------------- parameters (mm) ----------------
L       = 430.0      # overall length (19" rack bar)
T       = 6.0        # thickness (print-flat dimension, along Y)
H       = 31.0       # overall height = 25 slot depth + 6 spine
SPINE   = 6.0        # solid material under the slots
SLOT_W  = 4.0        # open slot width
SLOT_D  = 25.0       # open slot depth
PITCH   = 20.0       # slot pitch
N       = 20         # number of slots
HOLE_D  = 5.0        # mounting holes
EDGE    = 12.0       # mounting hole centre distance from each end
R       = SLOT_W / 2.0

# ---------------- bar ----------------
# centred at origin: X -215..215, Y -3..3, Z -15.5..15.5
bar = cq.Workplane("XY").box(L, T, H)

z_bottom  = -H / 2.0            # -15.5
floor_z   = z_bottom + SPINE    # -9.5  (slot floor, 6 mm spine below)
arc_c_z   = floor_z + R         # -7.5  (full-radius slot bottom)
top_z     = H / 2.0 + 1.0       # cut 1 mm past the top edge

rect_h  = top_z - arc_c_z
rect_cy = (top_z + arc_c_z) / 2.0

# one slot cutter: 4 mm wide through-slot with a full-radius (R2) bottom
slot = (cq.Workplane("XZ").center(0, rect_cy)
        .rect(SLOT_W, rect_h).extrude(T / 2.0 + 2.0, both=True))
slot = slot.union(cq.Workplane("XZ").center(0, arc_c_z)
                  .circle(R).extrude(T / 2.0 + 2.0, both=True))

x0 = -(N - 1) * PITCH / 2.0     # -190 -> slots centred on the bar
cutters = [slot.translate((x0 + i * PITCH, 0, 0)) for i in range(N)]
slots = cutters[0]
for c in cutters[1:]:
    slots = slots.union(c)

bar = bar.cut(slots)

# ---------------- mounting holes (through the thickness) ----------------
holes = (cq.Workplane("XZ")
         .pushPoints([(-(L / 2.0 - EDGE), 0.0), (L / 2.0 - EDGE, 0.0)])
         .circle(HOLE_D / 2.0)
         .extrude(T / 2.0 + 2.0, both=True))
bar = bar.cut(holes)

# ---------------- cable lead-in chamfers on the slot mouths ----------------
bar = bar.faces(">Z").edges().chamfer(1.0)

result = bar