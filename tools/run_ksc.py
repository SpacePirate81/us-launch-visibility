import sys, pickle, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mpl_toolkits.basemap import Basemap
from matplotlib.path import Path
from viewshed import DEM, run
m = Basemap(projection='cyl', llcrnrlon=-140, llcrnrlat=5, urcrnrlon=-50, urcrnrlat=65, resolution='i')
land = [Path(np.array(p.boundary)) for p in m.landpolygons]
lake = [Path(np.array(p.boundary)) for p in m.lakepolygons]
dem = DEM('data_l48_1km.npz')
LAT, LON = 28.6079, -80.6038   # LC-39A, NASA HAER FL-8-11-F UTM 17 538713 E 3164403 N
out = {}
for key, H in (('maxq', 7500), ('cutoff', 55900), ('lastburn', 162000)):
    out[('LC-39A Starship', key)] = run(dem, land, lake, LAT, LON, H); print(key, flush=True)
pickle.dump(out, open('viewshed_ksc.pkl', 'wb'))
