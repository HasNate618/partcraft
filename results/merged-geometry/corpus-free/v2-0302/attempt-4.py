import cadquery as cq

AXIS = ((0, 0, 0), (0, 0, 1))


def spin(pts):
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, *AXIS)


info = {}
try:
    outer_wp = spin([
        (30.4, 0.0), (31.0, 1.0), (38.0, 66.0), (38.8, 68.5),
        (38.8, 71.5), (37.0, 73.0), (0.0, 73.0), (0.0, 0.0),
    ])
    info["outer_wp_type"] = type(outer_wp.val()).__name__
    info["outer_solids"] = len(outer_wp.solids().vals())
    info["outer_vol"] = round(outer_wp.val().Volume(), 1)
except Exception as e:
    info["outer_err"] = repr(e)

try:
    cav_wp = spin([
        (28.78, 11.0), (35.5, 73.0), (0.0, 73.0), (0.0, 11.0),
    ])
    info["cav_solids"] = len(cav_wp.solids().vals())
    info["cav_vol"] = round(cav_wp.val().Volume(), 1)
except Exception as e:
    info["cav_err"] = repr(e)

raise RuntimeError(str(info))