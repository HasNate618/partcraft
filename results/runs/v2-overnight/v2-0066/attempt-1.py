import cadquery as cq

# ---- parameters (mm) ----
OD = 80.0              # wheel outside diameter
tube_r = 7.0           # rim cross-section radius -> 14 mm round section
rim_R = OD / 2 - tube_r  # 33 mm rim centreline radius
hub_d = 22.0           # hub diameter
bore_d = 12.0          # through bore for M8 threaded insert
H = 16.0               # overall height (hub top), clears 2 mm backing plate
spoke_t = 8.0          # spoke thickness (vertical)
spoke_w = 10.0         # spoke width (tangential)
n = 5                  # number of spokes

# rim: 14 mm round-section torus centred at mid-height
rim_solid = cq.Solid.makeTorus(rim_R, tube_r).translate((0, 0, H / 2))
rim = cq.Workplane("XY").add(rim_solid)

# hub: 22 mm dia, full 16 mm tall
hub = cq.Workplane("XY").circle(hub_d / 2).extrude(H)

# spoke path in XZ plane: gentle dish, sagging ~1.6 mm below hub centreline
path = (cq.Workplane("XZ")
        .moveTo(6.0, H / 2)
        .spline([(16.0, 6.8), (26.0, 6.4), (38.0, H / 2)]))

# spoke profile: 10 wide x 8 thick rectangle at path start, normal to path
prof = cq.Workplane("YZ", origin=(6.0, 0, H / 2)).rect(spoke_w, spoke_t)
spoke0 = prof.sweep(path, isFrenet=True)

# assemble wheel
wheel = hub.union(rim)
for i in range(n):
    wheel = wheel.union(spoke0.rotate((0, 0, 0), (0, 0, 1), i * 360.0 / n))

# 12 mm through bore for M8 threaded insert
wheel = wheel.faces(">Z").workplane().circle(bore_d / 2).cutThruAll()

result = wheel