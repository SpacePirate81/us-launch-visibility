import numpy as np
from scipy.ndimage import median_filter
from sites import horizon_km

def reach(r, H_m, L_km=15, smooth=5):
    """Per-azimuth distance (km) where the view ends: the last visible point
    before the first blocked stretch at least L_km long. Unknown terrain counts
    as visible out to the plain horizon."""
    geo = horizon_km(H_m)
    d = r['dist']
    v = r['vis'] | (r['unknown'] & (d[None, :] <= geo))
    b = (~v).astype(np.int32)
    cs = np.concatenate([np.zeros((b.shape[0], 1), np.int32), np.cumsum(b, 1)], 1)
    win = cs[:, L_km:] - cs[:, :-L_km]          # blocked count in window starting at j
    full = win >= L_km
    has = full.any(1)
    start = np.where(has, full.argmax(1), b.shape[1])
    idx = np.arange(b.shape[1])[None, :]
    lastv = np.where(v & (idx < start[:, None]), idx, -1).max(1)
    out = np.where(lastv >= 0, d[np.clip(lastv, 0, None)], 0.0)
    if smooth > 1:
        ext = np.concatenate([out[-smooth:], out, out[:smooth]])
        out = median_filter(ext, size=smooth)[smooth:-smooth]
    return out
