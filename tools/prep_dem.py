# Downsample USGS 100 m elevation (conterminous US) to ~1 km, keep Albers grid.
import sys, numpy as np, rasterio
from rasterio.enums import Resampling
src_path, out_path, fac = sys.argv[1], sys.argv[2], int(sys.argv[3])
with rasterio.open(src_path) as ds:
    print(ds.crs, ds.res, ds.width, ds.height, ds.dtypes, ds.nodata, ds.bounds)
    h, w = ds.height // fac, ds.width // fac
    arr = ds.read(1, out_shape=(h, w), resampling=Resampling.average, masked=True)
    t = ds.transform * ds.transform.scale(ds.width / w, ds.height / h)
    z = arr.astype('float32').filled(np.nan)
    np.savez_compressed(out_path, z=z, transform=np.array(t.to_gdal()), crs=str(ds.crs.to_wkt()))
    print('saved', z.shape, np.nanmin(z), np.nanmax(z))
