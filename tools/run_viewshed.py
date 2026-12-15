import sys, pickle, numpy as np, time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mpl_toolkits.basemap import Basemap
from matplotlib.path import Path
from viewshed import DEM, run
from sites import SITES, horizon_km
m = Basemap(projection='cyl', llcrnrlon=-140, llcrnrlat=5, urcrnrlon=-50, urcrnrlat=65, resolution='i')
land = [Path(np.array(p.boundary)) for p in m.landpolygons]
lake = [Path(np.array(p.boundary)) for p in m.lakepolygons]
dem = DEM('data_l48_1km.npz')
out = {}
for name, lat, lon, veh, pad, mq, co, lb in SITES:
    for key, H in (('maxq', mq), ('cutoff', co), ('lastburn', lb)):
        t = time.time()
        r = run(dem, land, lake, lat, lon, H)
        geo = horizon_km(H)
        vis, unk, d = r['vis'], r['unknown'], r['dist']
        inside = d[None, :] <= geo
        known = ~unk
        blocked_in = (~vis & inside & known).sum() / max((inside & known).sum(), 1)
        ext = (vis & ~inside & known).sum()
        out[(name, key)] = r
        print(f"{name:15s} {key:8s} H={H/1000:6.1f}km geo={geo:6.0f}km blocked_inside={blocked_in*100:5.1f}% extended_pts={ext} unknown={unk.mean()*100:4.1f}% ({time.time()-t:.0f}s)", flush=True)
pickle.dump(out, open('viewshed.pkl', 'wb'))
