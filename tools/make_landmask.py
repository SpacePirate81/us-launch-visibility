# Land/water mask on the printed-map grid (used for the shaded relief on the PNG maps).
import numpy as np
from mpl_toolkits.basemap import maskoceans
g = np.load('grid_main.npz')
land = ~np.ma.getmaskarray(maskoceans(g['lon'], g['lat'], np.ones_like(g['lon']), resolution='h', grid=1.25))
np.save('landmask_main.npy', land)
print('land fraction', land.mean())
