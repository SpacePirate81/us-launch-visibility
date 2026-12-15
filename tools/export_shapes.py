# Export the terrain-clipped visibility rings as GeoJSON polygons in lon/lat.
# Same reach rule and same pixel cleaning as the PNG maps, done on a per-site
# azimuthal-equidistant grid at the PNG's pixel size, so rings are not cut off at the map frame.
import sys, json, pickle, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pyproj import CRS, Transformer, Geod
from shapely.geometry import Polygon, MultiPolygon, mapping
from shapely.geometry.polygon import orient
from shapely.ops import transform as stransform
from render import shape_clean
from reach import reach
from basegrid import make_map, W

PIX_M = make_map().urcrnrx / W          # PNG pixel size in meters (2,995 m)
GEOD = Geod(ellps='WGS84')

def ring_polygon(r, H_m, lat0, lon0, simplify_m=400.0):
    rr = reach(r, H_m, smooth=1)                      # km per azimuth, before shape cleaning
    n = len(r['az'])
    R = (rr.max() + 30.0) * 1000.0
    ax_ = np.arange(-R, R + PIX_M, PIX_M)
    X, Y = np.meshgrid(ax_, ax_)
    az = np.mod(np.degrees(np.arctan2(X, Y)), 360.0)   # AEQD: true azimuth and distance from center
    d = np.hypot(X, Y) / 1000.0
    ai = np.round(az / (360.0 / n)).astype(int) % n
    msk = shape_clean(d <= rr[ai]).astype(float)
    P = 3
    mp = np.pad(msk, P, constant_values=0.0)
    axp = np.concatenate([ax_[0] - PIX_M * np.arange(P, 0, -1), ax_, ax_[-1] + PIX_M * np.arange(1, P + 1)])
    XP, YP = np.meshgrid(axp, axp)
    fig = plt.figure(); cs = plt.contour(XP, YP, mp, levels=[0.5]); plt.close(fig)
    polys = [Polygon(seg) for seg in cs.allsegs[0] if len(seg) >= 4]
    if not polys:
        raise ValueError(f'no ring outline found for site at {lat0}, {lon0}')
    geom = None
    for p in sorted(polys, key=lambda q: -abs(q.area)):
        p = p.buffer(0)
        geom = p if geom is None else geom.symmetric_difference(p)
    geom = geom.simplify(simplify_m, preserve_topology=True)
    if not isinstance(geom, (Polygon, MultiPolygon)):          # e.g. GeometryCollection: keep the area parts
        geom = MultiPolygon([g for g in getattr(geom, 'geoms', []) if isinstance(g, Polygon) and g.area > 0])
    aeqd = CRS.from_proj4(f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m")
    tr = Transformer.from_crs(aeqd, CRS.from_epsg(4326), always_xy=True)
    g = stransform(lambda x, y, z=None: tr.transform(x, y), geom)
    parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
    parts = [orient(p, 1.0) for p in parts if p.area > 0]
    g = parts[0] if len(parts) == 1 else MultiPolygon(parts)
    def rnd(o):
        if isinstance(o, (list, tuple)):
            if len(o) and isinstance(o[0], (int, float)): return [round(o[0], 5), round(o[1], 5)]
            return [rnd(i) for i in o]
        return o
    gj = mapping(g)
    out = {'type': gj['type'], 'coordinates': rnd(gj['coordinates'])}
    # how far the drawn ring reaches: geodesic distance from the site to the outer edge, in km
    xs = [x for p in parts for x, _ in p.exterior.coords]
    ys = [y for p in parts for _, y in p.exterior.coords]
    d = GEOD.inv([lon0] * len(xs), [lat0] * len(xs), xs, ys)[2]
    return out, float(np.min(d)) / 1000.0, float(np.max(d)) / 1000.0
