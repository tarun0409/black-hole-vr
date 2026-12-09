"""RING-01/01 image-order diagnostic views (shaders/ring_view.glsl). Non-default; "off" compiles nothing."""

VIEWS = {
    "off": None,
    "normal": 0,            # compiled with the diagnostic hooks, unchanged output
    "classification": 1,    # fate: escape, capture, excluded, step budget, stopped by an opaque disk
    "critical": 2,          # the critical curve alpha = alpha_c (geometric overlay, no radiance)
    "order-map": 3,         # colour of the largest contribution: disk crossing index 1-4, >= 5, or sky
    "order-1": 11,          # disk light of the k-th geometric crossing of the disk plane only
    "order-2": 12,
    "order-3": 13,
    "order-4": 14,
    "order-5+": 15,
    "disk": 20,             # all disk light
    "sky": 21,              # sky light (diffuse and stars), after the disk's transmission
    "stars": 22,            # point stars only (lens sky modes)
    "diffuse": 23,          # diffuse sky only (lens sky modes)
}


def set_view(program, view: str) -> None:
    if view not in VIEWS:
        raise ValueError(f"Unknown ring view {view}")
    if VIEWS[view] is not None and "ring_view" in program:
        program["ring_view"].value = VIEWS[view]
