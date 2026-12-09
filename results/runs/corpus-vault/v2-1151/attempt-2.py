import cadquery as cq

# ---------------- parameters (mm) ----------------
RIM_OD, RIM_ID, RIM_W = 80.0, 56.0, 12.0   # rim OD 80, radial width 12 -> ID 56, axial width 12
HUB_OD, HUB_L = 22.0, 20.0                 # hub 22 dia x 20 long
BORE_D = 9.1                               # bore for 9 mm shaft
N_SPOKES, SPOKE_W, SPOKE_H = 3, 6.0, 10.0  # three spokes, 6 thick, 10 tall
PIN_D, PIN_L, PIN_R = 5.0, 20.0, 28.0      # crank pin: dia 5, 20 long, at 28 mm radius
GRIP_D, GRIP_L = 12.0, 30.0                # grip sleeve dia 12, 30 long
ZAX = cq.Vector(0, 0, 1)

# rim ring (z -6 .. +6)
rim = (cq.Workplane("XY", origin=(0, 0, -RIM_W / 2.0))
       .circle(RIM_OD / 2.0).circle(RIM_ID / 2.0).extrude(RIM_W)).val()

# hub with 9.1 bore and lead-in chamfers (z -10 .. +10)
hub = (cq.Workplane("XY", origin=(0, 0, -HUB_L / 2.0))
       .circle(HUB_OD / 2.0).circle(BORE_D / 2.0).extrude(HUB_L)
       .edges(">Z or <Z").chamfer(0.8)).val()

# three spokes: bars from the centre out to r=32 (into the rim), 6 wide x 10 tall
parts = [rim, hub]
for i in range(N_SPOKES):
    ang = 360.0 / N_SPOKES * i
    bar = cq.Solid.makeBox(32.0, SPOKE_W, SPOKE_H, cq.Vector(0, -SPOKE_W / 2.0, -SPOKE_H / 2.0))
    parts.append(bar.rotate(cq.Vector(0, 0, 0), ZAX, ang))

# crank pin: dia 5 x 20 long, axis parallel to the wheel axis at r=28 (on the +X spoke line),
# sunk 2 mm into the spoke top so it is anchored in solid material
parts.append(cq.Solid.makeCylinder(PIN_D / 2.0, PIN_L, cq.Vector(PIN_R, 0, 3.0), ZAX))

# grip sleeve: dia 12 x 30 long, coaxial with the pin, 6 mm clear of the rim face so it can spin
grip = (cq.Workplane("XY", origin=(PIN_R, 0, 12.0))
        .circle(GRIP_D / 2.0).extrude(GRIP_L)
        .edges(">Z or <Z").chamfer(1.5)).val()
parts.append(grip)

part = parts[0].fuse(*parts[1:]).clean()
result = cq.Workplane(obj=part)

print("volume:", part.Volume())
print("bbox:", part.BoundingBox())
print("solids:", len(result.solids().vals()))