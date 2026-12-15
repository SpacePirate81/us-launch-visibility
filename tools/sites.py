import math
R_EARTH_KM = 6371.0
OBS_M = 2.0
def horizon_km(h_m):
    return 3.57 * (math.sqrt(OBS_M) + math.sqrt(h_m))
# name, lat, lon, vehicle, pad_m, maxq_m, cutoff_m, lastburn_m
SITES = [
    ("Vandenberg", 34.73, -120.57, "Falcon 9", 70, 9800, 55100, 178000),
    ("Starbase", 26.0, -97.16, "Starship", 124, 7500, 55900, 162000),
    ("Cape Canaveral", 28.5, -80.6, "Falcon 9", 70, 10600, 55100, 167000),
    ("Wallops", 37.84, -75.48, "Electron", 18, 11000, 66000, 189000),
]
