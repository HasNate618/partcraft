import cadquery as cq

# Three-tier stepped spice rack, all dimensions in mm
W, D = 180.0, 220.0          # overall width / depth
T, LIP_H, LIP_T = 12.0, 6.0, 5.0   # shelf thickness, front lip height, lip thickness
UP, BACK = 45.0, 70.0        # step up / step back per tier
SIDE, SPINE_T = 8.0, 8.0     # side panel and rear spine thickness
POCK_D, POCK_DEPTH, PITCH = 34.0, 4.0, 40.0  # jar pockets (32 mm jars), pitch
FIL = 4.0
SHELF_D = 80.0               # shelf depth = 70 step + 10 overlap

tops = [T, T + UP, T + 2 * UP]        # 12, 57, 102
fronts = [0.0, BACK, 2 * BACK]        # 0, 70, 140
top_z = tops[-1]

# Stepped side panels; profile corners filleted in the panel plane
pts = [(0, 0), (D, 0), (D, top_z), (2 * BACK, top_z),
       (2 * BACK, T + UP), (BACK, T + UP), (BACK, T), (0, T)]

def panel(x0):
    p = (cq.Workplane("YZ").polyline(pts).close()
         .extrude(SIDE).translate((x0, 0, 0)))
    es = [e for e in p.edges("|X").vals() if e.Center().z > 1.0]  # skip bottom edges
    return p.newObject(es).fillet(FIL)

parts = [panel(0.0), panel(W - SIDE)]

for fy, tz in zip(fronts, tops):
    parts.append(cq.Workplane("XY").box(W, SHELF_D, T, centered=False)
                 .translate((0, fy, tz - T)))                      # shelf slab
    parts.append(cq.Workplane("XY").box(W, LIP_T, LIP_H, centered=False)
                 .translate((0, fy, tz)))                          # front lip

parts.append(cq.Workplane("XY").box(W, SPINE_T, top_z, centered=False)
             .translate((0, D - SPINE_T, 0)))                      # rear spine

rack = parts[0]
for p in parts[1:]:
    rack = rack.union(p)

# 34 mm circular pockets, 4 per shelf at 40 mm pitch
pock_ys = [42.0, 112.5, 178.5]
pock_xs = [30.0, 70.0, 110.0, 150.0]
for tz, py in zip(tops, pock_ys):
    for px in pock_xs:
        cutter = (cq.Workplane("XY").circle(POCK_D / 2).extrude(POCK_DEPTH + 1)
                  .translate((px, py, tz - POCK_DEPTH)))
        rack = rack.cut(cutter)

# 4 mm fillets on remaining vertical corner edges (robust, per-edge fallback)
def try_fillet(rk, r):
    es = rk.edges("|Z").vals()
    try:
        return rk.newObject(es).fillet(r)
    except Exception:
        pass
    for e in es:
        c = e.Center()
        match = [e2 for e2 in rk.edges("|Z").vals()
                 if (e2.Center() - c).Length < 0.6]
        if not match:
            continue
        for rr in (r, 3.0, 2.0):
            try:
                rk = rk.newObject(match).fillet(rr)
                break
            except Exception:
                pass
    return rk

rack = try_fillet(rack, FIL)

result = rack