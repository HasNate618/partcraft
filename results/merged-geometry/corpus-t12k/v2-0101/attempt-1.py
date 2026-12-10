import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
plate_r   = 30.0      # wall plate radius
plate_t   = 8.0       # wall plate thickness (along Y, wall at y=0)
screw_z   = 19.0      # screw hole offset in Z
shank_d   = 4.5       # M4 clearance hole
cs_d      = 9.0       # countersink head dia (90 deg)
tube_r    = 6.5       # hook arm radius
neck_len  = 22.0      # straight arm length (from wall face)
bend_R    = 16.0      # bend centreline radius
bend_ang  = 140.0     # bend sweep in degrees
ball_r    = 8.5       # safety knob at the tip

# ---------------- wall plate ----------------
plate = (cq.Workplane("XY").circle(plate_r).extrude(plate_t)
         .rotate((0, 0, 0), (1, 0, 0), -90))          # y = 0 .. plate_t

# ---------------- straight arm ----------------
neck = (cq.Workplane("XY").circle(tube_r).extrude(neck_len)
        .rotate((0, 0, 0), (1, 0, 0), -90))           # y = 0 .. neck_len

# ---------------- tapered root boss ----------------
taper = cq.Solid.makeCone(11.0, tube_r, neck_len - plate_t,
                          pnt=cq.Vector(0, plate_t, 0),
                          dir=cq.Vector(0, 1, 0))

# ---------------- bend (revolved tube segment) ----------------
bend = (cq.Workplane("XZ").workplane(offset=-neck_len)
        .circle(tube_r)
        .revolve(bend_ang, (0, bend_R), (1, bend_R)))

# ---------------- tip knob ----------------
ang = math.radians(bend_ang)
tip_y = neck_len + bend_R * math.sin(ang)
tip_z = bend_R - bend_R * math.cos(ang)
ball = cq.Workplane("XY").sphere(ball_r).translate((0, tip_y, tip_z))

# ---------------- fuse ----------------
hook = (plate
        .union(cq.Workplane(obj=taper))
        .union(neck)
        .union(bend)
        .union(ball))

# ---------------- screw holes + countersinks ----------------
csk_len = (cs_d - shank_d) / 2.0 / math.tan(math.radians(45))   # 2.25
cutters = []
for zz in (screw_z, -screw_z):
    cutters.append(cq.Solid.makeCylinder(
        shank_d / 2.0, plate_t + 2.0,
        pnt=cq.Vector(0, -1.0, zz), dir=cq.Vector(0, 1, 0)))
    cutters.append(cq.Solid.makeCone(
        shank_d / 2.0, cs_d / 2.0, csk_len,
        pnt=cq.Vector(0, plate_t - csk_len, zz), dir=cq.Vector(0, 1, 0)))

for c in cutters:
    hook = hook.cut(cq.Workplane(obj=c))

result = hook.clean()