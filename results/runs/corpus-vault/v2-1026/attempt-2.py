import cadquery as cq

R_OUT, RIM_W, RIM_H = 50.0, 9.0, 11.0
RIM_ROF, RIM_RIF, RIM_CH = 3.5, 2.5, 1.5
RI = R_OUT - RIM_W
K = 0.29289

rim = (
    cq.Workplane("XZ")
    .moveTo(RI, 0)
    .lineTo(R_OUT - RIM_CH, 0)
    .lineTo(R_OUT, RIM_CH)
    .lineTo(R_OUT, RIM_H - RIM_ROF)
    .threePointArc((R_OUT - RIM_ROF * K, RIM_H - RIM_ROF * K), (R_OUT - RIM_ROF, RIM_H))
    .lineTo(RI + RIM_RIF, RIM_H)
    .threePointArc((RI + RIM_RIF * K, RIM_H - RIM_RIF * K), (RI, RIM_H - RIM_RIF))
    .close()
    .revolve(360.0, (0, 0, 0), (0, 0, 1))
)

print("RIM BBOX:", rim.val().BoundingBox())
print("RIM VOL :", rim.val().Volume())
result = rim