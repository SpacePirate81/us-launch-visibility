# Terrain-aware line of sight from the ground to a rocket at altitude H directly above the launch site.
# Uses USGS 100 m elevation (downsampled to ~1 km). Earth curvature, no refraction (matches 3.57*sqrt(h)).
import sys, json, numpy as np
from pyproj import Geod, Transformer, CRS
from matplotlib.path import Path
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from sites import SITES, R_EARTH_KM, OBS_M, horizon_km

geod = Geod(ellps='WGS84')

class DEM:
    def __init__(self, npz):
        d = np.load(npz, allow_pickle=True)
        self.z = d['z']; g = d['transform']
        self.x0, self.dx, _, self.y0, _, self.dy = g
        self.to_dem = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_wkt(str(d['crs'])), always_xy=True)
    def sample(self, lon, lat):
        x, y = self.to_dem.transform(lon, lat)
        c = np.floor((x - self.x0) / self.dx).astype(int)
        r = np.floor((y - self.y0) / self.dy).astype(int)
        ok = (r >= 0) & (r < self.z.shape[0]) & (c >= 0) & (c < self.z.shape[1])
        out = np.full(lon.shape, np.nan, dtype='float32')
        out[ok] = self.z[r[ok], c[ok]]
        return out

def run(dem, landpaths, lakepaths, lat0, lon0, H_m, n_az=1800, step_km=1.0, extra_km=300.0):
    D = horizon_km(H_m) + extra_km
    dist = np.arange(step_km, D + step_km, step_km)
    az = np.arange(n_az) * 360.0 / n_az
    AZ, DI = np.meshgrid(az, dist, indexing='ij')
    lon, lat, _ = geod.fwd(np.full(AZ.shape, lon0), np.full(AZ.shape, lat0), AZ, DI * 1000.0)
    z = dem.sample(lon.ravel(), lat.ravel()).reshape(AZ.shape)
    nan = np.isnan(z) | ((z == 0) & ((lat < 23.4) | ((lon > -79.3) & (lat < 27.3))))  # outside USGS coverage (Cuba, Bahamas, far Mexico)
    pts = np.column_stack([lon[nan], lat[nan]])
    land = np.zeros(len(pts), bool); lake = np.zeros(len(pts), bool)
    for p in landpaths:
        bb = p.get_extents()
        sel = (pts[:,0]>=bb.x0)&(pts[:,0]<=bb.x1)&(pts[:,1]>=bb.y0)&(pts[:,1]<=bb.y1)
        if sel.any(): land[sel] |= p.contains_points(pts[sel])
    for p in lakepaths:
        bb = p.get_extents()
        sel = (pts[:,0]>=bb.x0)&(pts[:,0]<=bb.x1)&(pts[:,1]>=bb.y0)&(pts[:,1]<=bb.y1)
        if sel.any(): lake[sel] |= p.contains_points(pts[sel])
    unknown_pt = np.zeros(AZ.shape, bool)
    unknown_pt[nan] = land | lake          # land with no USGS elevation
    zf = np.where(nan, 0.0, z) / 1000.0    # km; open water = sea level
    unknown = np.maximum.accumulate(unknown_pt, axis=1)  # once a ray crosses no-data land, everything beyond is unknown
    e = zf - DI**2 / (2 * R_EARTH_KM)
    H = H_m / 1000.0
    s = (e - H) / DI
    prev = np.maximum.accumulate(s, axis=1)
    prev = np.concatenate([np.full((n_az, 1), -np.inf), prev[:, :-1]], axis=1)
    vis = (e + OBS_M / 1000.0 - H) / DI >= prev
    return dict(az=az, dist=dist, vis=vis, unknown=unknown, onland=~nan | unknown_pt, D=D)
