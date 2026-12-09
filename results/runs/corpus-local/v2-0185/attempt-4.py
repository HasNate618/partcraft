import cadquery as cq

# ---------------- global dimensions ----------------
W, H, T = 200.0, 150.0, 3.0          # outer frame, plate thickness
OW, OH = 160.0, 110.0                # central opening
zf = T / 2.0                         # top face of plate (z = +1.5)

GAP   = 2.0                          # bag pinch gap under each clip
LIP_T = 1.5                          # clip lip thickness
CLIP_L = 15.0                        # clip length
CLIP_W = 20.0                        # clip width
top = OH / 2.0                       # 55.0 -> opening edge at y=+55
stem_out, stem_in = top + 9.0, top + 6.0   # stem sits 6..9 mm out on the border

# ---------------- flat plate, rounded outer corners ----------------
plate = cq.Workplane("XY").rect(W, H).extrude(T)
plate = plate.edges("|Z").fillet(10.0)

# ---------------- central opening, rounded corners ----------------
opening = (cq.Workplane("XY").rect(OW, OH).extrude(T * 3)
           .edges("|Z").fillet(6.0)
           .translate((0, 0, -T)))
frame = plate.cut(opening)

# ---------------- one clip (gripping hook pointing inward) ----------------
stem = (cq.Workplane("XY")
        .box(CLIP_W, stem_out - stem_in, GAP + LIP_T + 0.5)
        .translate((0, (stem_out + stem_in) / 2.0, zf - 0.5 + (GAP + LIP_T + 0.5) / 2.0)))
lip_tip = stem_out - CLIP_L              # 49.0 -> 6 mm overhang past opening edge
z_gap  = zf + GAP                        # 3.50 -> underside of lip at the stem
z_top  = zf + GAP + LIP_T                # 5.00 -> top of clip
lead   = lip_tip + 7.0                   # 56.0 -> start of the lead-in taper

# lip profile drawn in the Y-Z plane, extruded across the clip width
lip = (cq.Workplane("YZ")
       .polyline([(lip_tip, z_gap + 0.7), (lip_tip, z_top),
                  (stem_out, z_top), (stem_out, z_gap), (lead, z_gap)])
       .close()
       .extrude(CLIP_W / 2.0, both=True))
clip = stem.union(lip)

# ---------------- four clips, one per opening edge ----------------
result = frame
for ang in (0, 90, 180, 270):
    result = result.union(clip.rotate((0, 0, 0), (0, 0, 1), ang))

# ---------------- two 10 mm finger holes at the top corners ----------------
for sx in (-1, 1):
    hole = (cq.Workplane("XY").circle(5.0).extrude(T * 4)
            .translate((sx * 90.0, 65.0, -T * 2)))
    result = result.cut(hole)

print("extent:", result.val().BoundingBox().xlen, result.val().BoundingBox().ylen, result.val().BoundingBox().zlen)