import cadquery as cq

FLANGE_R, BARREL_R, FLARE_H, BARREL_L, FLANGE_T = 21.0, 13.0, 8.0, 12.0, 2.5
Z_BB = FLANGE_T + FLARE_H
Z_BT = Z_BB + BARREL_L
Z_FT = Z_BT + FLARE_H
H = Z_FT + FLANGE_T

prof = [(0.0,0.0),(FLANGE_R,0.0),(FLANGE_R,FLANGE_T),(BARREL_R,Z_BB),
        (BARREL_R,Z_BT),(FLANGE_R,Z_FT),(FLANGE_R,H),(0.0,H)]

body = (cq.Workplane("XZ").moveTo(*prof[0]).polyline(prof[1:]).close()
        .revolve(360.0,(0,0,0),(0,1,0)))
print("BBOX", body.val().BoundingBox().xlen, body.val().BoundingBox().ylen,
      body.val().BoundingBox().zlen, body.val().Volume())
result = body.val()