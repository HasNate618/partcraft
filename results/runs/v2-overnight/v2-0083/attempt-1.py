import cadquery as cq

# Wall plate covering an old ethernet (RJ45) socket opening.
# Assumed dimensions (typical everyday values, mm):
#   Plate: 90 x 90 x 3, rounded corners R6
#   Socket cutout: 16.5 x 13.5 rectangular hole (old RJ45 jack opening), centered
#   Two screw holes: 4.5 mm dia, 60 mm apart (vertical), countersunk for M4 flat-head screws

plate_w = 90.0
plate_h = 90.0
plate_t = 3.0
corner_r = 6.0

cut_w = 16.5   # ethernet opening width
cut_h = 13.5   # ethernet opening height

screw_d = 4.5
csk_d = 9.0
csk_angle = 90.0
screw_spacing = 60.0

result = (
    cq.Workplane("XY")
    .rect(plate_w, plate_h)
    .extrude(plate_t)
    .edges("|Z")
    .fillet(corner_r)
    # central ethernet socket cutout
    .faces(">Z")
    .workplane()
    .rect(cut_w, cut_h)
    .cutThruAll()
    # two countersunk screw holes
    .faces(">Z")
    .workplane()
    .pushPoints([(0, screw_spacing / 2), (0, -screw_spacing / 2)])
    .cskHole(screw_d, csk_d, csk_angle)
)