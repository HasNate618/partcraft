import cadquery as cq

W  = 150.0   # overall width (X)
D  = 40.0    # depth (Y)
T  = 5.0     # plate / wall thickness
H  = 60.0    # clear height of the side walls below the top plate
HF = H + T   # overall height
R  = 6.0     # inside bend fillet

# --- blank: inverted-U profile extruded to the 40 mm depth ---
profile = (
    cq.Workplane("XZ")
    .polyline([(-W/2, 0), (W/2, 0), (W/2, HF), (-W/2, HF)])
    .close()
    .extrude(D/2, both=True)
)

# --- remove the inner volume so only the 5 mm top plate + 5 mm walls remain ---
notch = (
    cq.Workplane("XZ")
    .polyline([(-(W/2 - T), -1), ((W/2 - T), -1), ((W/2 - T), H), (-(W/2 - T), H)])
    .close()
    .extrude(D, both=True)
)
body = profile.cut(notch)

# --- 6 mm fillets on the two 90 degree inside bends ---
bend_edges = body.edges("|Y").filter(
    lambda e: abs(e.Center().z - H) < 1e-6 and abs(abs(e.Center().x) - (W/2 - T)) < 1e-6
)
body = body.fillet(R, bend_edges)

# --- 5 mm mounting holes, 80 mm apart, through the top plate ---
body = body.faces(">Z").workplane().pushPoints([(-40, 0), (40, 0)]).hole(5.0)

result = body