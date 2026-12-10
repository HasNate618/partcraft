import cadquery as cq

# ---------------- parameters (mm) ----------------
plate_t   = 2.5     # backing plate thickness (goes against the stand)
teeth_h   = 8.0     # height of the teeth off the backing plate
spine_h   = 10.0    # solid bottom rail (cables rest on it)
tooth_len = 36.0    # length of each tooth
wall      = 2.4     # tooth thickness
end_wall  = 3.0     # end wall thickness

# channel widths: 2 thick (power), 4 medium (HDMI), 6 thin (USB/3.5mm)
slots = [8.0, 8.0, 6.0, 6.0, 6.0, 6.0, 3.6, 3.6, 3.6, 3.6, 3.6, 3.6]

# ---------------- X layout ----------------
walls = []
cursor = 0.0
walls.append((cursor, end_wall)); cursor += end_wall
for i, s in enumerate(slots):
    cursor += s
    w = wall if i < len(slots) - 1 else end_wall
    walls.append((cursor, w))
    cursor += w

L    = cursor
Ytot = spine_h + tooth_len
Ztot = plate_t + teeth_h

def box_at(x, y, z, dx, dy, dz):
    return cq.Workplane("XY").box(dx, dy, dz, centered=False).translate((x, y, z))

# backing plate (flat, sits against the TV stand / wall)
part = box_at(0, 0, 0, L, Ytot, plate_t)

# bottom rail + teeth
part = part.union(box_at(0, 0, plate_t, L, spine_h, teeth_h))
for (x, w) in walls:
    part = part.union(box_at(x, spine_h, plate_t, w, tooth_len, teeth_h))

# two mounting holes through the bottom rail
for hx in (12.0, L - 12.0):
    part = part.cut(
        cq.Workplane("XY").center(hx, spine_h / 2).circle(2.1).extrude(Ztot)
    )

result = part