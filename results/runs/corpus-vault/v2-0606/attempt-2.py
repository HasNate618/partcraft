import cadquery as cq

# ---------------- battery sizes (nominal, mm) ----------------
AA_D, AA_L   = 14.5, 50.5
AAA_D, AAA_L = 10.5, 44.5

CLR      = 0.65     # radial clearance per side
RIB      = 2.4      # rib between neighbouring rows
WALL     = 3.0      # outer wall thickness
H        = 14.0     # overall tray height
PROTRUDE = 3.0      # how far battery tops stand above the rim
COL_RIB  = 4.0      # rib between the two battery columns
LABEL_W  = 10.0     # wide divider carrying the size labels

AA_R, AAA_R   = AA_D / 2 + CLR, AAA_D / 2 + CLR     # 7.90 / 5.90
AA_TL, AAA_TL = AA_L + 3.5, AAA_L + 3.0             # 54.0 / 47.5
AA_ZAX  = H + PROTRUDE - AA_D / 2 + CLR             # 10.40
AAA_ZAX = H + PROTRUDE - AAA_D / 2 + CLR            # 12.40

COL_C   = (AA_TL + COL_RIB) / 2.0                   # 29.0
INNER_X = 2 * AA_TL + COL_RIB                       # 112.0
X       = INNER_X + 2 * WALL                        # 118.0

ROWS = [("AAA", 2 * AAA_R), ("AAA", 2 * AAA_R), ("LABEL", LABEL_W),
        ("AA", 2 * AA_R), ("AA", 2 * AA_R), ("AA", 2 * AA_R)]
Y = 2 * WALL + sum(w for _, w in ROWS) + RIB * (len(ROWS) - 1)

# ---------------- blank ----------------
tray = (cq.Workplane("XY")
        .box(X, Y, H, centered=(True, True, False))
        .edges("|Z").fillet(4.0)
        .faces(">Z").edges().fillet(1.0))

# ---------------- troughs ----------------
cyls, boxes = [], []
y = WALL
label_cy = 0.0
for name, w in ROWS:
    yc = -Y / 2 + y + w / 2
    if name == "LABEL":
        label_cy = yc
    else:
        r   = AA_R if name == "AA" else AAA_R
        zax = AA_ZAX if name == "AA" else AAA_ZAX
        tl  = AA_TL if name == "AA" else AAA_TL
        for xc in (-COL_C, COL_C):
            cyls.append(cq.Solid.makeCylinder(r, tl, cq.Vector(xc - tl / 2, yc, zax),
                                              cq.Vector(1, 0, 0)))
            boxes.append(cq.Solid.makeBox(tl, 2 * r, H + 1 - zax,
                                          cq.Vector(xc - tl / 2, yc - r, zax)))
    y += w + RIB

tray = tray.cut(cq.Workplane("XY").newObject([cyls[0].fuse(*cyls[1:]).clean()]))
tray = tray.cut(cq.Workplane("XY").newObject([boxes[0].fuse(*boxes[1:]).clean()]))

# ---------------- engraved size labels on the divider ----------------
def label(txt, fontsize, cy, pitch):
    """Engrave each glyph individually on a fixed pitch so that no sliver of
    material thinner than a nozzle is left between neighbouring letters."""
    x = -(len(txt) - 1) * pitch / 2.0
    for ch in txt:
        wp = cq.Workplane("XY").text(ch, fontsize=fontsize, distance=1.1)
        bbs = [o.BoundingBox() for o in wp.objects]
        cx = (min(b.xmin for b in bbs) + max(b.xmax for b in bbs)) / 2
        yy = (min(b.ymin for b in bbs) + max(b.ymax for b in bbs)) / 2
        z1 = max(b.zmax for b in bbs)
        tray.cut(wp.translate((x - cx, cy - yy, H + 0.5 - z1)))
        x += pitch

label("AAA", 5.0, label_cy - 2.6, 4.0)
label("AA",  5.0, label_cy + 2.6, 4.0)

result = tray.clean()