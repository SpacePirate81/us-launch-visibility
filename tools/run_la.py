import sys, pickle, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mpl_toolkits.basemap import Basemap
from matplotlib.path import Path
from viewshed import DEM, run
m = Basemap(projection='cyl', llcrnrlon=-140, llcrnrlat=5, urcrnrlon=-50, urcrnrlat=65, resolution='i')
land = [Path(np.array(p.boundary)) for p in m.landpolygons]
lake = [Path(np.array(p.boundary)) for p in m.lakepolygons]
dem = DEM('data_l48_1km.npz')
LAT, LON = 29.6466076, -92.4531922   # Pecan Island, USGS GNIS 543568
out = {}
for key, H in (('maxq', 7500), ('cutoff', 55900), ('lastburn', 162000)):
    out[('Pecan Island Starship', key)] = run(dem, land, lake, LAT, LON, H); print(key, flush=True)
pickle.dump(out, open('viewshed_la.pkl', 'wb'))
