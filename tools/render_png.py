# Full v7 layout: relief, contours, terrain-shaped rings, labels, legend, Kodiak inset, scale bar.
import sys, os, pickle, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Rectangle, FancyBboxPatch
from scipy.ndimage import gaussian_filter, distance_transform_edt
from mpl_toolkits.basemap import Basemap, maskoceans
from render import COL, FT, shape_clean, geod
from basegrid import make_map, W, H
from sites import SITES, horizon_km
from reach import reach
from viewshed import DEM

STYLE = {
 'day': dict(water='#A9C6DA', land='#F3EFE6', coast='#8A9AA6', country='#B9B2A6', state='#CFC8BB',
             text='#2B2B2B', tag='white', tag_alpha=0.88, shade_alpha=0.6, contour='#6B5B45',
             fill_alpha=0.30, outer_key='cutoff', outer_lab='High plume only',
             title='Where you can see a US launch: daytime', strong='black', bar_alt='white',
             spa_fc='white', spa_tc='black'),
 'twilight': dict(water='#141B28', land='#1F2738', coast='#5C6B82', country='#77819A', state='#46516A',
             text='white', tag='#262D3D', tag_alpha=0.9, shade_alpha=0.30, contour='#A7B1C2',
             fill_alpha=0.38, outer_key='lastburn', outer_lab='High plume only',
             title='Where you can see a US launch: twilight', strong='white', bar_alt='#262D3D',
             spa_fc='white', spa_tc='black', shade_light=True,
             col={'Vandenberg': '#34C3A0', 'Starbase': '#A884E8', 'Cape Canaveral': '#F28C3A', 'Wallops': '#EE5E73'}),
}
SPA = (32.99, -106.97); KSC = (28.6079, -80.6038); KOD = (57.43, -152.34)
PECAN = (29.6466076, -92.4531922)   # USGS GNIS 543568, Pecan Island populated place
PLANNED = [('viewshed_ksc.pkl', 'LC-39A Starship', KSC, '#D2691E'),
           ('viewshed_la.pkl', 'Pecan Island Starship', PECAN, '#7E57B5')]; KOD = (57.43, -152.34)
LABEL_POS = {'Vandenberg': (22, 0, 'left'), 'Starbase': (22, 0, 'left'),
             'Cape Canaveral': (22, 0, 'left'), 'Wallops': (22, 0, 'left')}

def tag(ax, x, y, s, st, size=38, weight='bold', color=None, ha='left', va='center', z=12, pad=0.25, fc=None):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color or st['text'], ha=ha, va=va, zorder=z,
            bbox=dict(boxstyle=f'round,pad={pad}', fc=fc or st['tag'], ec='none', alpha=st['tag_alpha']))

def light_shade(hs, mask, k=1.6, amax=0.45):
    # dark map: sunlit slopes lighten, shaded slopes darken, flat ground unchanged
    d = hs - np.sin(np.radians(45))
    rgba = np.zeros(hs.shape + (4,))
    up = d > 0
    rgba[up, :3] = 1.0
    rgba[..., 3] = np.clip(np.abs(d) * k, 0, amax)
    rgba[mask, 3] = 0
    return rgba

def relief(ax, m, z, land, X, st, extent):
    zf = np.where(np.isnan(z), 0, z)
    ls = LightSource(azdeg=315, altdeg=45)
    dx = X[0,1]-X[0,0]
    hs = ls.hillshade(zf, vert_exag=10, dx=dx, dy=dx)
    if st.get('shade_light', False):
        ax.imshow(light_shade(hs, np.isnan(z) | ~land), extent=extent, origin='lower', zorder=2, interpolation='bilinear')
        return
    shade = np.ma.masked_where(np.isnan(z) | ~land, 1 - hs)
    ax.imshow(shade, extent=extent, origin='lower', cmap='Greys', vmin=0, vmax=1.1,
              alpha=st['shade_alpha'], zorder=2, interpolation='bilinear')

def draw(out, mode='day'):
    st = STYLE[mode]
    g = np.load('grid_main.npz'); X, Y, lon, lat, z = g['X'], g['Y'], g['lon'], g['lat'], g['z']
    vs = pickle.load(open('viewshed.pkl', 'rb'))
    m = make_map()
    fig = plt.figure(figsize=(W/100, H/100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    m.drawmapboundary(fill_color=st['water'], linewidth=0, ax=ax)
    m.fillcontinents(color=st['land'], lake_color=st['water'], ax=ax, zorder=1)
    land = np.load('landmask_main.npy')
    relief(ax, m, z, land, X, st, (0, m.urcrnrx, 0, m.urcrnry))
    # copy the nearest known elevation into no-data cells so the data edge doesn't draw a fake contour,
    # then hide contour lines over no-data ground
    nod = np.isnan(z)
    zs = gaussian_filter(z[tuple(distance_transform_edt(nod, return_distances=False, return_indices=True))], 1.2)
    zs = np.ma.masked_where(nod, zs)
    lv = [1000.0, 2000.0, 3000.0, 4000.0]
    cs = ax.contour(X, Y, zs, levels=lv, colors=st['contour'], linewidths=0.7, alpha=0.5, zorder=3)
    ax.clabel(cs, cs.levels, fmt={l: f"{int(round(l/FT)):,} ft" for l in lv}, fontsize=15,
              inline=True, inline_spacing=3, colors=st['contour'])
    m.drawcoastlines(linewidth=0.5, color=st['coast'], ax=ax, zorder=4)
    m.drawcountries(linewidth=0.7, color=st['country'], ax=ax, zorder=4)
    m.drawstates(linewidth=0.6, color=st['state'], ax=ax, zorder=4)
    az_cache = {}
    for name, la, lo, veh, pad, mq, co, lb in SITES:
        c = st.get('col', COL)[name]
        if name not in az_cache:
            a, _, dd = geod.inv(np.full(lon.shape, lo), np.full(lon.shape, la), lon, lat)
            az_cache[name] = (np.mod(a, 360.0), dd / 1000.0)
        A, D = az_cache[name]
        for key, Hm, kind in (('maxq', mq, 'fill'), (st['outer_key'], co if st['outer_key']=='cutoff' else lb, 'ring')):
            r = vs[(name, key)]
            rr = reach(r, Hm, smooth=1)
            n = len(r['az']); ai = np.round(A / (360.0 / n)).astype(int) % n
            msk = shape_clean(D <= rr[ai]).astype(float)
            if kind == 'fill':
                ax.contourf(X, Y, msk, levels=[0.5, 1.5], colors=[c], alpha=st['fill_alpha'], zorder=5)
                ax.contour(X, Y, msk, levels=[0.5], colors=[c], linewidths=1.8, zorder=6)
            else:
                ax.contour(X, Y, msk, levels=[0.5], colors=[c], linewidths=3.0, zorder=6)
        x0, y0 = m(lo, la)
        ax.plot(x0, y0, 'o', ms=18, mfc=c, mec='white', mew=2.4, zorder=9)
        pr = 8 * m.urcrnrx / W / 1000
        dxp, dyp, ha = LABEL_POS[name]
        sc = m.urcrnrx / W
        tag(ax, x0 + (pr*1000 + dxp*sc) * (1 if ha=='left' else -1), y0 + dyp*sc, 'Cape\nCanaveral' if name == 'Cape Canaveral' else name, st, ha=ha)
    for pkl, sid, (la, lo), c in PLANNED:
        c = st.get('col', COL)['Cape Canaveral' if 'LC-39A' in sid else 'Starbase']
        vk = pickle.load(open(pkl, 'rb'))
        a_, _, dd = geod.inv(np.full(lon.shape, lo), np.full(lon.shape, la), lon, lat)
        A, D = np.mod(a_, 360.0), dd / 1000.0
        for key, Hm, lw in (('maxq', 7500, 2.0), (st['outer_key'], 55900 if st['outer_key']=='cutoff' else 162000, 3.0)):
            r = vk[(sid, key)]
            rr = reach(r, Hm, smooth=1)
            n = len(r['az']); ai = np.round(A / (360.0 / n)).astype(int) % n
            msk = shape_clean(D <= rr[ai]).astype(float)
            ax.contour(X, Y, msk, levels=[0.5], colors=[c], linewidths=lw, linestyles=[(0, (6, 4))], zorder=6)
    # Starbase, Louisiana (planned; dashed rings drawn above)
    px, py = m(PECAN[1], PECAN[0]); sc = m.urcrnrx / W
    ax.plot(px, py, 'o', ms=16, mfc='white', mec=st.get('col', COL)['Starbase'], mew=3.5, zorder=9)
    tag(ax, px - 16*sc, py + 12*sc, 'Starbase, Louisiana', st, size=28, ha='right', va='bottom')
    tag(ax, px + 22*sc, py, 'Planned', st, size=24, color=st['strong'], ha='left', va='center')
    # Spaceport America
    sx, sy = m(SPA[1], SPA[0]); sc = m.urcrnrx / W
    ax.plot(sx, sy, 'o', ms=13, mfc=st['text'], mec='white', mew=2.2, zorder=8)
    tag(ax, sx + 22*sc, sy + 26*sc, 'Spaceport America\nSuborbital only', st, size=36, color=st['spa_tc'], fc=st['spa_fc'], ha='left', va='bottom')
    ax.set_xlim(0, m.urcrnrx); ax.set_ylim(0, m.urcrnry)
    # title and legend
    ax.text(30/W, 1-62/H, st['title'], transform=ax.transAxes, fontsize=56, fontweight='bold', color=st['text'], va='center', zorder=12)
    fig.canvas.draw(); rend = fig.canvas.get_renderer()
    ly = 130; x = 30
    chips = [('dot', 'Launch site'), ('fill', 'Visible near max-Q'), ('ring', st['outer_lab']), ('dash', 'Starship, planned')]
    for kind, lab in chips:
        cy = 1 - ly/H
        if kind == 'dot':
            ax.plot([(x+16)/W], [cy], 'o', ms=22, mfc=st['text'], mec='white', mew=2, transform=ax.transAxes, zorder=12, clip_on=False)
        elif kind == 'dash':
            ax.add_patch(Rectangle((x/W, 1-(ly+17)/H), 34/W, 34/H, transform=ax.transAxes, fc='none', ec=st['text'], lw=3.2, ls=(0, (4, 3)), zorder=12))
        else:
            if kind == 'fill':
                ax.add_patch(Rectangle((x/W, 1-(ly+17)/H), 34/W, 34/H, transform=ax.transAxes, fc=st['text'], alpha=0.30, ec='none', zorder=12))
            ax.add_patch(Rectangle((x/W, 1-(ly+17)/H), 34/W, 34/H, transform=ax.transAxes, fc='none', ec=st['text'],
                                   lw=1.8 if kind == 'fill' else 3.2, zorder=12))
        t = ax.text((x+48)/W, cy, lab, transform=ax.transAxes, fontsize=28, color=st['text'], va='center', zorder=12,
                    bbox=dict(boxstyle='round,pad=0.12', fc=st['tag'], ec='none', alpha=0.6))
        x += 48 + t.get_window_extent(renderer=rend).width + 36
    # scale bar 0-250-500 miles, measured along the ground at the bar's location
    bx, by = 1430, 1080-50
    blon, blat = m(bx*sc, (1080-by)*sc, inverse=True)      # map y runs up from the bottom edge
    elon, elat, _ = geod.fwd(blon, blat, 90.0, 500*1609.344)
    ex, ey = m(elon, elat); L = np.hypot(ex - bx*sc, ey - (1080-by)*sc) / sc
    for i in range(4):
        ax.add_patch(Rectangle(((bx + i*L/4)/W, (1080-by-6)/H), (L/4)/W, 12/H, transform=ax.transAxes,
                     fc=st['text'] if i % 2 == 0 else st['bar_alt'], ec=st['text'], lw=1.2, zorder=12))
    for xx_, s_, ha_ in ((bx, '0', 'center'), (bx+L/2, '250', 'center'), (bx+L-24, '500 miles', 'left')):
        ax.text(xx_/W, (1080-by+20)/H, s_, transform=ax.transAxes, fontsize=28, fontweight='bold',
                color=st['text'], ha=ha_, va='bottom', zorder=12,
                bbox=dict(boxstyle='round,pad=0.12', fc=st['tag'], ec='none', alpha=0.7))
    # Kodiak inset
    ix, iy, iw, ih = 40, 1080-1048, 300, 260
    ia = fig.add_axes([ix/W, iy/H, iw/W, ih/H])
    am = Basemap(projection='aea', lat_0=58.0, lon_0=-152.5, lat_1=55, lat_2=65, width=1.2e6, height=1.2e6*ih/iw, resolution='i', ax=ia)
    am.drawmapboundary(fill_color=st['water'], linewidth=0, ax=ia)
    am.fillcontinents(color=st['land'], lake_color=st['water'], ax=ia, zorder=1)
    gx = np.linspace(0, am.urcrnrx, 300); gy = np.linspace(0, am.urcrnry, 260)
    GX, GY = np.meshgrid(gx, gy); glon, glat = am(GX, GY, inverse=True)
    az_ = DEM('data_ak_2km.npz').sample(glon.ravel(), glat.ravel()).reshape(GX.shape)
    gl = ~np.ma.getmaskarray(maskoceans(glon, glat, np.ones_like(glon), resolution='i', grid=1.25))
    zf = np.where(np.isnan(az_), 0, az_)
    hs = LightSource(azdeg=315, altdeg=45).hillshade(zf, vert_exag=10, dx=gx[1]-gx[0], dy=gx[1]-gx[0])
    if st.get('shade_light', False):
        ia.imshow(light_shade(hs, np.isnan(az_) | ~gl), extent=(0, am.urcrnrx, 0, am.urcrnry), origin='lower', zorder=2)
    else: ia.imshow(np.ma.masked_where(np.isnan(az_) | ~gl, 1 - hs), extent=(0, am.urcrnrx, 0, am.urcrnry), origin='lower',
              cmap='Greys', vmin=0, vmax=1.1, alpha=st['shade_alpha'], zorder=2, interpolation='bilinear')
    am.drawcoastlines(linewidth=0.5, color=st['coast'], ax=ia, zorder=4)
    kx, ky = am(KOD[1], KOD[0])
    ia.plot(kx, ky, 'o', ms=13, mfc=st['text'], mec='white', mew=2.2, zorder=8)
    ia.set_xlim(0, am.urcrnrx); ia.set_ylim(0, am.urcrnry)
    for s in ia.spines.values(): s.set_edgecolor('#8A8A8A'); s.set_linewidth(1.2)
    ia.set_xticks([]); ia.set_yticks([])
    ia.text(0.5, 0.96, 'Kodiak, Alaska', transform=ia.transAxes, ha='center', va='top', fontsize=26, fontweight='bold',
            color=st['text'], zorder=10, bbox=dict(boxstyle='round,pad=0.15', fc=st['tag'], ec='none', alpha=0.8))
    fig.savefig(out, dpi=100); plt.close(fig)

if __name__ == '__main__':
    draw(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'day')
