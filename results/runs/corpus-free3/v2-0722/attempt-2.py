import cadquery as cq

# ---------- dimensions (mm) ----------
PLATE_T   = 3.0     # thickness of the adhesive pad (Y)
PLATE_W   = 26.0    # pad width  (X)
PLATE_H   = 24.0    # pad height (Z)
PLATE_TOP = -6.0    # pad top, relative to the cable axis
PLATE_BOT = PLATE_TOP - PLATE_H

BORE_R    = 3.4     # 6.8 mm bore -> grips a 6.5 mm HDMI jacket
CRADLE_HW = 6.0     # cradle half width in X
CRADLE_ZB = -6.0
CRADLE_ZT =  6.0
CLIP_Y0   = 18.0    # cradle front face (sits just behind the connector body)
CLIP_Y1   = 29.0    # cradle back face

# ---------- sticky pad that goes on the TV back ----------
plate = (cq.Workplane("XY")
         .box(PLATE_W, PLATE_T, PLATE_H)
         .translate((0, PLATE_T / 2.0, (PLATE_TOP + PLATE_BOT) / 2.0))
         .edges("|Y").fillet(5.0))

# ---------- curved arm: reaches out from the panel and up to the cable axis ----------
fin = (cq.Workplane("YZ")
       .moveTo(1.5, -14.0)
       .lineTo(1.5, -30.0)
       .lineTo(11.0, -30.0)
       .spline([(13.0, -24.0), (18.0, -16.0), (21.5, -9.0), (23.0, -6.0)],
               includeCurrent=True)
       .lineTo(18.5, -6.0)
       .close()
       .extrude(5.0, both=True))

# ---------- snap cradle block ----------
cradle = (cq.Workplane("XY")
          .box(2.0 * CRADLE_HW, CLIP_Y1 - CLIP_Y0, CRADLE_ZT - CRADLE_ZB)
          .translate((0, (CLIP_Y0 + CLIP_Y1) / 2.0, (CRADLE_ZT + CRADLE_ZB) / 2.0)))

body = plate.union(fin).union(cradle)

# ---------- cable bore ----------
mid_y = (CLIP_Y0 + CLIP_Y1) / 2.0
bore = (cq.Workplane("XZ", origin=(0, mid_y, 0))
        .circle(BORE_R)
        .extrude(20.0, both=True))

# ---------- snap slot with lead-in funnel ----------
slot = (cq.Workplane("XZ", origin=(0, mid_y, 0))
        .polyline([(-3.6, 7.0), (3.6, 7.0), (2.7, 3.2),
                   (2.7, -2.2), (-2.7, -2.2), (-2.7, 3.2)])
        .close()
        .extrude(20.0, both=True))

body = body.cut(bore).cut(slot)
body = body.faces(">Z").edges().chamfer(0.7)

result = body