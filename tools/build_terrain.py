# Terrain layers for the web map: 1,000 m contours (GeoJSON) and a shaded-relief image in Web Mercator.
import sys, json, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from scipy.ndimage import gaussian_filter, distance_transform_edt
from shapely.geometry import LineString
from viewshed import DEM
OUT = sys.argv[1]
FT = 0.3048
W0, E0, S0, N0 = -126.0, -65.0, 23.0, 50.0
dem = DEM('data_l48_1km.npz')
# EPSG:5070 Albers: standard parallels 29.5 and 45.5 N, central meridian 96 W
LON0_ALBERS = -96.0
CONE_N = (np.sin(np.radians(29.5)) + np.sin(np.radians(45.5))) / 2.0

# contours, 1,000 to 4,000 m, labeled in feet
lon = np.arange(W0, E0, 0.02); lat = np.arange(S0, N0, 0.02)
LON, LAT = np.meshgrid(lon, lat)
z = dem.sample(LON.ravel(), LAT.ravel()).reshape(LON.shape)
# Where there's no elevation data, copy the nearest known value so the edge of the data doesn't draw a fake cliff,
# then drop any line that runs through no-data ground.
nodata = np.isnan(z)
idx = distance_transform_edt(nodata, return_distances=False, return_indices=True)
zs = gaussian_filter(z[tuple(idx)], 1.5)
fig = plt.figure(); cs = plt.contour(LON, LAT, zs, levels=[1000, 2000, 3000, 4000]); plt.close(fig)
ci = lambda v, lo, n: np.clip(np.round((v - lo) / 0.02).astype(int), 0, n - 1)
feats = []
for lev, segs in zip(cs.levels, cs.allsegs):
    for s in segs:
        if len(s) < 8: continue
        if nodata[ci(s[:, 1], S0, len(lat)), ci(s[:, 0], W0, len(lon))].any(): continue
        ls = LineString(s).simplify(0.008)
        c = [[round(x, 4), round(y, 4)] for x, y in ls.coords]
        if len(c) < 4: continue
        feats.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': c},
                      'properties': {'elevation_m': int(lev), 'elevation_ft': int(round(lev / FT)),
                                     'label': f"{int(round(lev / FT)):,} ft"}})
json.dump({'type': 'FeatureCollection', 'name': 'contours-1000m', 'features': feats},
          open(f'{OUT}/data/contours-1000m.geojson', 'w'), separators=(',', ':'))
print('contours', len(feats))

# shaded relief, computed on the 1 km elevation grid, resampled to Web Mercator
zf = np.where(np.isnan(dem.z), 0, dem.z).astype(float)
# plain (un-normalized) hillshade so flat ground equals sin(45 deg) and gets no tint
gy_, gx_ = np.gradient(zf * 3.0, 1000.0)          # rows run north to south in the elevation grid
slope = np.arctan(np.hypot(gx_, gy_))
aspect = np.arctan2(-gx_, gy_)                   # direction the slope faces, radians from grid north
# Albers grid north differs from true north by the meridian convergence; turn the aspect to true north
cols = dem.x0 + (np.arange(dem.z.shape[1]) + 0.5) * dem.dx
rows = dem.y0 + (np.arange(dem.z.shape[0]) + 0.5) * dem.dy
CX, RY = np.meshgrid(cols, rows)
gamma = np.zeros_like(CX)
step = 400
for i in range(0, CX.shape[0], step):                # in strips to keep memory down
    lon_, _ = dem.to_dem.transform(CX[i:i+step], RY[i:i+step], direction='INVERSE')
    gamma[i:i+step] = np.radians(CONE_N * (lon_ - LON0_ALBERS))
aspect = aspect + gamma
az, alt = np.radians(315.0), np.radians(45.0)
hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
Wpx = 2400
merc = lambda la: np.log(np.tan(np.pi / 4 + np.radians(la) / 2))
yN, yS = merc(N0), merc(S0)
Hpx = int(round(Wpx * (yN - yS) / np.radians(E0 - W0)))
xs = W0 + (np.arange(Wpx) + 0.5) * (E0 - W0) / Wpx
ys = yN - (np.arange(Hpx) + 0.5) * (yN - yS) / Hpx
lats = np.degrees(2 * np.arctan(np.exp(ys)) - np.pi / 2)
GX, GY = np.meshgrid(xs, lats)
x, y = dem.to_dem.transform(GX.ravel(), GY.ravel())
c = np.floor((x - dem.x0) / dem.dx).astype(int); r = np.floor((y - dem.y0) / dem.dy).astype(int)
ok = (r >= 0) & (r < dem.z.shape[0]) & (c >= 0) & (c < dem.z.shape[1])
h = np.full(GX.size, np.sin(np.radians(45))); zz = np.full(GX.size, np.nan)
h[ok] = hs[r[ok], c[ok]]; zz[ok] = dem.z[r[ok], c[ok]]
h = h.reshape(GX.shape); zz = zz.reshape(GX.shape)
d = h - np.sin(np.radians(45))
rgba = np.zeros(GX.shape + (4,))
rgba[d > 0, :3] = 1.0
rgba[..., 3] = np.clip(np.abs(d) * 1.4, 0, 0.5)
rgba[np.isnan(zz) | (zz == 0), 3] = 0
plt.imsave(f'{OUT}/data/relief.png', rgba)
json.dump({'image': 'relief.png', 'bounds': [[S0, W0], [N0, E0]], 'projection': 'Web Mercator (EPSG:3857), north up',
           'source': 'USGS 100-Meter Resolution Elevation of the Conterminous United States (resampled to 1 km)'},
          open(f'{OUT}/data/relief.json', 'w'), indent=1)
print('relief', Wpx, Hpx)
