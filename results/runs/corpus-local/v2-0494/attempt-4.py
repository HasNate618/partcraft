import cadquery as cq

# ---------------- parameters ----------------
PLATE_L, PLATE_W, PLATE_T = 150.0, 90.0, 8.0
PLATE_CX = 20.0          # plate spans x: -55 .. +95
CAT_T = 36.0
EYE_R, EYE_H = 6.0, 3.0

# ---------------- base plate -----------------
plate = (
    cq.Workplane("XY")
    .box(PLATE_L, PLATE_W, PLATE_T, centered=(True, True, False))
    .translate((PLATE_CX, 0, 0))
    .edges("|Z").fillet(16.0)
    .faces(">Z").edges().chamfer(1.5)
)

# ---------------- sitting cat silhouette (in XZ plane) ---------------
cat = (
    cq.Workplane("XZ")
    .moveTo(36, 6)                              # front toe, sunk 2mm into plate
    .lineTo(36, 46)                             # front of front legs
    .threePointArc((39, 66), (32, 82))          # chest
    .lineTo(28, 92)                             # neck front
    .threePointArc((37, 108), (32, 124))        # chin / cheek
    .lineTo(28, 136)                            # forehead
    .threePointArc((19, 146), (6, 148))         # top of head
    .lineTo(12, 166)                            # front ear tip
    .lineTo(-2, 147)                            # between the ears
    .lineTo(-18, 168)                           # back ear tip
    .lineTo(-30, 144)                           # outer side of back ear
    .threePointArc((-38, 130), (-34, 116))      # back of head
    .threePointArc((-34, 106), (-30, 96))       # nape
    .threePointArc((-44, 74), (-46, 52))        # back
    .threePointArc((-50, 26), (-44, 6))         # haunch
    .close()                                    # bottom, back to the toe
    .extrude(CAT_T / 2.0, both=True)
)

# ---------------- curling tail (fused onto the back) -----------------
tail = (
    cq.Workplane("XZ")
    .moveTo(-34, 14)
    .threePointArc((-58, 45), (-54, 92))        # outer edge, sweeping up
    .threePointArc((-49, 97), (-44, 90))        # rounded tip
    .threePointArc((-48, 48), (-34, 14))        # inner edge, back into body
    .close()
    .extrude(10.0, both=True)
)

# ---------------- googly eyes (printable, self-supporting cones) -----
eye_a = cq.Solid.makeCone(EYE_R, EYE_R * 0.55, EYE_H,
                          cq.Vector(12, CAT_T / 2.0, 116), cq.Vector(0, 1, 0))
eye_b = cq.Solid.makeCone(EYE_R, EYE_R * 0.55, EYE_H,
                          cq.Vector(12, -CAT_T / 2.0, 116), cq.Vector(0, -1, 0))

# ---------------- assemble -------------------------------------------
part = plate.union(cat)
part = part.union(tail)
part = part.union(cq.Workplane(obj=eye_a))
part = part.union(cq.Workplane(obj=eye_b))

result = part.clean().val()