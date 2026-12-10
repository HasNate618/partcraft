import cadquery as cq
import math

# ---------------- parameters (mm) ----------------
major_d   = 26.4                 # BSP 3/4 major diameter
major_r   = major_d / 2.0        # 13.2
minor_r   = 12.05                # thread root / core cylinder
pitch     = 1.8
thr_len   = 18.0                 # threaded body length

flange_r  = 17.0                 # 34 mm flange
flange_h  = 2.0

head_r    = 15.0                 # 30 mm knurled head
head_h    = 12.0

hex_af    = 14.0                 # hex socket across flats (14 mm key)
hex_depth = 8.0

z_flange_top = thr_len + flange_h      # 20
z_top        = z_flange_top + head_h   # 32

# ---------------- threaded body ----------------
core = cq.Workplane("XY").circle(minor_r).extrude(thr_len + 1.0)

helix_r = 12.5
helix = cq.Wire.makeHelix(pitch, thr_len + 2.0, helix_r)
prof = (
    cq.Workplane("XZ")
    .polyline([(11.80, -0.85), (13.20, -0.30), (13.20, 0.30), (11.80, 0.85)])
    .close()
)
thread = prof.sweep(cq.Workplane(obj=helix), isFrenet=True).translate((0, 0, -2.0))

body = core.union(thread)

# ---------------- flange between thread and head ----------------
flange = cq.Workplane("XY").workplane(offset=thr_len).circle(flange_r).extrude(flange_h)
body = body.union(flange)

# ---------------- knurled head ----------------
head = cq.Workplane("XY").workplane(offset=z_flange_top).circle(head_r).extrude(head_h)
body = body.union(head)

# trim thread lead-in below z = 0
body = body.cut(cq.Workplane("XY").workplane(offset=-8.0).rect(80, 80).extrude(8.0))

# straight knurl: vertical flute grooves around the head
n = 32
cutter_r = 1.1
cutter_pos_r = 15.45
pts = [(cutter_pos_r * math.cos(2 * math.pi * i / n),
        cutter_pos_r * math.sin(2 * math.pi * i / n)) for i in range(n)]
knurl = (cq.Workplane("XY").workplane(offset=z_flange_top)
         .pushPoints(pts).circle(cutter_r).extrude(head_h))
body = body.cut(knurl)

# ---------------- hex socket in the head top ----------------
hex_R = (hex_af / 2.0) / math.cos(math.pi / 6.0)
hex_pts = [(hex_R * math.cos(math.radians(60 * i)),
            hex_R * math.sin(math.radians(60 * i))) for i in range(6)]
hex_tool = (cq.Workplane("XY").workplane(offset=z_top - hex_depth)
            .polyline(hex_pts).close().extrude(hex_depth + 0.5))
body = body.cut(hex_tool)

result = body