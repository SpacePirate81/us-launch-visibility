import sys, numpy as np, pickle, math
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LightSource, to_rgb
from scipy.ndimage import gaussian_filter, binary_opening, binary_closing
from pyproj import Geod
from basegrid import make_map, W, H
from sites import SITES, horizon_km
from reach import reach

for f in fm.findSystemFonts():
    if 'Inter' in f: fm.fontManager.addfont(f)
plt.rcParams['font.family'] = 'Inter'
geod = Geod(ellps='WGS84')
COL = {'Vandenberg': '#1E8C74', 'Starbase': '#7E57B5', 'Cape Canaveral': '#D2691E', 'Wallops': '#B83A4B'}
LAND = '#F3EFE6'; WATER_DAY = '#A9C6DA'
FT = 0.3048

def disk(rad):
    y, x = np.ogrid[-rad:rad+1, -rad:rad+1]
    return x*x + y*y <= rad*rad

OPEN_PX, CLOSE_PX = 10, 6
def shape_clean(msk):
    P = 2 * OPEN_PX
    mp = np.pad(msk, P, mode='edge')
    m2 = binary_closing(binary_opening(mp, structure=disk(OPEN_PX)), structure=disk(CLOSE_PX))
    return (gaussian_filter(m2.astype(float), 2.0) > 0.5)[P:-P, P:-P]

def site_lookup(r, lon0, lat0, lon, lat):
    az, _, d = geod.inv(np.full(lon.shape, lon0), np.full(lon.shape, lat0), lon, lat)
    az = np.mod(az, 360.0); d = d / 1000.0
    n = len(r['az']); ai = np.round(az / (360.0 / n)).astype(int) % n
    di = np.round(d).astype(int) - 1
    ok = (di >= 0) & (di < len(r['dist']))
    vis = np.zeros(lon.shape, bool); unk = np.ones(lon.shape, bool)
    vis[ok] = r['vis'][ai[ok], di[ok]]; unk[ok] = r['unknown'][ai[ok], di[ok]]
    return vis, unk, d

def draw(out, mode='day', terrain=True, relief=True, contours=True, title=None):
    g = np.load('grid_main.npz'); X, Y, lon, lat, z = g['X'], g['Y'], g['lon'], g['lat'], g['z']
    vs = pickle.load(open('viewshed.pkl', 'rb'))
    m = make_map()
    fig = plt.figure(figsize=(W/100, H/100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    water = WATER_DAY
    m.drawmapboundary(fill_color=water, linewidth=0, ax=ax)
    m.fillcontinents(color=LAND, lake_color=water, ax=ax, zorder=1)
    land = np.load('landmask_main.npy')
    if relief:
        zf = np.where(np.isnan(z), 0, z)
        ls = LightSource(azdeg=315, altdeg=45)
        dx = X[0,1]-X[0,0]
        hs = ls.hillshade(zf, vert_exag=10, dx=dx, dy=dx)
        shade = np.ma.masked_where(np.isnan(z) | ~land, 1 - hs)
        ax.imshow(shade, extent=(0, m.urcrnrx, 0, m.urcrnry), origin='lower', cmap='Greys', vmin=0, vmax=1.1, alpha=0.6, zorder=2, interpolation='bilinear')
    if contours:
        zs = gaussian_filter(np.where(np.isnan(z), -500, z), 1.2)
        lv = [1000.0, 2000.0, 3000.0, 4000.0]
        cs = ax.contour(X, Y, zs, levels=lv, colors='#6B5B45', linewidths=0.6, alpha=0.5, zorder=3)
        fmt = {l: f"{int(round(l/FT)):,} ft" for l in lv}
        ax.clabel(cs, cs.levels, fmt=fmt, fontsize=13, inline=True, inline_spacing=2, colors='#6B5B45')
    m.drawcoastlines(linewidth=0.5, color='#8A9AA6', ax=ax, zorder=4)
    m.drawcountries(linewidth=0.6, color='#B9B2A6', ax=ax, zorder=4)
    m.drawstates(linewidth=0.5, color='#CFC8BB', ax=ax, zorder=4)
    outer_key = 'cutoff' if mode == 'day' else 'lastburn'
    for name, la, lo, veh, pad, mq, co, lb in SITES:
        c = COL[name]
        for key, Hm, kind in (('maxq', mq, 'fill'), (outer_key, co if mode=='day' else lb, 'ring')):
            r = vs[(name, key)]; geo = horizon_km(Hm)
            if terrain:
                rr = reach(r, Hm, smooth=1)
                az, _, dd = geod.inv(np.full(lon.shape, lo), np.full(lon.shape, la), lon, lat)
                n = len(r['az']); ai = np.round(np.mod(az, 360.0) / (360.0 / n)).astype(int) % n
                msk = (dd / 1000.0) <= rr[ai]
                msk = shape_clean(msk)
                if kind == 'fill':
                    ax.contourf(X, Y, msk.astype(float), levels=[0.5, 1.5], colors=[c], alpha=0.30, zorder=5)
                    ax.contour(X, Y, msk.astype(float), levels=[0.5], colors=[c], linewidths=1.6, zorder=6)
                else:
                    ax.contour(X, Y, msk.astype(float), levels=[0.5], colors=[c], linewidths=2.4, zorder=6)
            else:
                lons, lats, _ = geod.fwd(np.full(361, lo), np.full(361, la), np.arange(361.0), np.full(361, geo*1000))
                xx, yy = m(lons, lats)
                if kind == 'fill':
                    ax.fill(xx, yy, color=c, alpha=0.30, lw=0, zorder=5)
                ax.plot(xx, yy, color=c, lw=2.4 if kind == 'ring' else 1.6, zorder=6)
        x0, y0 = m(lo, la)
        ax.plot(x0, y0, 'o', ms=9, mfc=c, mec='white', mew=1.8, zorder=8)
        ax.text(x0, y0, '  '+name, fontsize=20, fontweight='bold', color='#2B2B2B', zorder=9, va='center')
    ax.set_xlim(0, m.urcrnrx); ax.set_ylim(0, m.urcrnry)
    if title: ax.text(0.015, 0.95, title, transform=ax.transAxes, fontsize=34, fontweight='bold', color='#2B2B2B', zorder=10)
    fig.savefig(out, dpi=100); plt.close(fig)
if __name__ == '__main__':
    draw(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else 'day', title=sys.argv[3] if len(sys.argv)>3 else None)
