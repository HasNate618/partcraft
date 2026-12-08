import cadquery as cq

pts = [
    (52.75, 0.0), (52.75, 16.0), (56.0, 20.0), (56.0, 24.0),
    (49.5, 24.0), (49.5, 32.0), (51.75, 36.0), (49.5, 37.0),
    (48.5, 40.0), (47.0, 40.0), (47.0, 20.0), (50.25, 20.0),
    (50.25, 16.8), (49.05, 16.0), (50.25, 12.0), (50.25, 0.0),
]
result = cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 0, 1))
print("solids:", len(result.solids().vals()))
print("valid:", result.val().isValid())