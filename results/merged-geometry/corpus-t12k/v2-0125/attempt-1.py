import cadquery as cq

# ---------------- parameters (mm) ----------------
PLATE_L, PLATE_W, PLATE_T, CORNER_R = 110.0, 32.0, 4.0, 5.0

WALL_T = 2.0        # clip wall thickness
CLIP_LEN = 12.0     # clip length along the cable direction (Y)
GAP_CLEAR = 7.5     # clear gap between neighbouring clips
CHAMFER = 0.8       # outer top edge chamfer on each wall

# (channel inner width, wall height)  -- thickest -> thinnest cable
CLIPS = [(8.5, 9.8), (6.5, 8.2), (4.5, 6.6), (3.5, 5.8)]

# ---- lay the clips out along X with even clear gaps
halves = [w / 2.0 + WALL_T for w, h in CLIPS]
total = 2.0 * sum(halves) + GAP_CLEAR * (len(CLIPS) - 1)
centres, cursor = [], -total / 2.0
for hw in halves:
    centres.append(cursor + hw)
    cursor += 2.0 * hw + GAP_CLEAR


def wall_profile(w, h):
    """Closed 2D profile of the +X wall of one clip (u = X, v = Z)."""
    gw = max(0.35, 0.08 * w)      # rounded lip reach inward
    c = min(2.5, 0.35 * w)        # lip height at its tip
    inn, out = w / 2.0, w / 2.0 + WALL_T
    return [
        (inn, 0.0),
        (inn, h - c),             # inner face
        (inn - gw, h),            # lip tip
        (out - CHAMFER, h),       # flat top
        (out, h - CHAMFER),       # 45 deg lead-in chamfer
        (out, 0.0),               # outer face
    ]


def clip(w, h):
    """One flexible snap clip: two mirrored walls, open to the top."""
    right = cq.Workplane("XZ").polyline(wall_profile(w, h)).close().extrude(CLIP_LEN / 2.0, both=True)
    left = right.mirror("YZ")
    return right.union(left)


# ---------------- base plate (adhesive pad + screws) ----------------
result = (
    cq.Workplane("XY")
    .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
    .edges("|Z")
    .fillet(CORNER_R)
)

# two countersunk screw holes on the centre line, outboard of the clips
result = (
    result.faces(">Z").workplane()
    .pushPoints([(-48.0, 0.0), (48.0, 0.0)])
    .cskHole(4.2, 8.0, 90.0)
)

# ---------------- clips ----------------
for (w, h), xc in zip(CLIPS, centres):
    result = result.union(clip(w, h).translate((xc, 0.0, PLATE_T)))

result = result.clean()