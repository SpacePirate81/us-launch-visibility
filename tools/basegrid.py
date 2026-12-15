# Build the map pixel grid (Lambert conformal, same as v6) and sample USGS elevation onto it.
import sys, numpy as np, pickle
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mpl_toolkits.basemap import Basemap
from viewshed import DEM
W, H = 1920, 1080
def make_map(width_m=5.75e6, lat0=37.2, lon0c=-97.0, resolution='i'):
    h_m = width_m * H / W
    return Basemap(projection='lcc', lon_0=-97, lat_1=33, lat_2=45, lat_0=lat0,
                   width=width_m, height=h_m, resolution=resolution)
if __name__ == '__main__':
    m = make_map()
    xs = np.linspace(0, m.urcrnrx, W); ys = np.linspace(0, m.urcrnry, H)
    X, Y = np.meshgrid(xs, ys)
    lon, lat = m(X, Y, inverse=True)
    dem = DEM('data_l48_1km.npz')
    z = dem.sample(lon.ravel(), lat.ravel()).reshape(X.shape)
    np.savez_compressed('grid_main.npz', X=X, Y=Y, lon=lon, lat=lat, z=z)
    print('grid', z.shape, np.nanmax(z))
