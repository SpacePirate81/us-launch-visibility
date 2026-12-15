# Google Earth KMZ and uMap file, written from the same GeoJSON the web map reads.
import sys, json, zipfile, html, math
from pyproj import Geod
OUT = sys.argv[1]
D = f'{OUT}/data'
rings = {m: json.load(open(f'{D}/rings-{m}.geojson')) for m in ('day', 'twilight')}
sites = json.load(open(f'{D}/sites.geojson'))
contours = json.load(open(f'{D}/contours-1000m.geojson'))
MODE_NAME = {'day': 'Daytime', 'twilight': 'Twilight'}
geod = Geod(ellps='WGS84')

def kml_color(hexc, alpha):
    r, g, b = hexc[1:3], hexc[3:5], hexc[5:7]
    return f'{int(round(alpha*255)):02x}{b}{g}{r}'.lower()

def polys(geom):
    return geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]

def coords(ring):
    return ' '.join(f'{x},{y},0' for x, y in ring)

def dashes(ring, on_km=12.0, off_km=8.0, step_km=1.0):
    """Split a ring into dash segments of on_km, gaps of off_km, measured along the ground."""
    pts = []
    for (x0, y0), (x1, y1) in zip(ring[:-1], ring[1:]):
        dist = geod.inv(x0, y0, x1, y1)[2] / 1000.0
        n = max(1, int(math.ceil(dist / step_km)))
        mid = geod.npts(x0, y0, x1, y1, n - 1) if n > 1 else []
        seg = [(x0, y0)] + list(mid)
        for i, p in enumerate(seg):
            pts.append((p, dist / n))
    pts.append((ring[-1], 0.0))
    out, cur, s, period = [], [], 0.0, on_km + off_km
    for (p, dd) in pts:
        if (s % period) < on_km: cur.append(p)
        elif cur:
            cur.append(p); out.append(cur); cur = []
        s += dd
    if len(cur) > 1: out.append(cur)
    return [c for c in out if len(c) > 1]

def event_text(p):
    return f"{p['event']}, {p['event_time']}"

def ring_rows(p):
    rows = [('Site', p['site'] + (', planned' if p['planned'] else '')), ('Shows', p['label']),
            ('Vehicle', p['vehicle'] + (', planned' if p['planned'] else '')),
            ('Altitude used', f"{p['altitude_m']:,} m ({p['altitude_ft']:,} ft)"),
            ('Moment', event_text(p)),
            ('Reference flight', p['reference_flight'])]
    if p.get('flight_note'): rows.append(('Why this flight', p['flight_note']))
    rows += [('Altitude source', p['altitude_source']),
             ('Horizon over flat ground', f"{p['plain_horizon_mi']:,.1f} mi"),
             ('Ring reaches', f"{p['reach_min_mi']:,.1f} to {p['reach_max_mi']:,.1f} mi"),
             ('Assumes', 'Rocket shown straight above the pad')]
    return rows

def pin_rows(p):
    if p['id'] == 'spaceport-america':
        return [('Flights', 'Suborbital only'), ('Rings', 'None drawn')]
    if p['id'] == 'kodiak':
        return [('Site', 'Pacific Spaceport Complex, Alaska'), ('Rings', 'None drawn')]
    rows = [('Status', 'Planned Starship site' if p['status'] == 'planned' else 'Active'),
            ('Vehicle', f"{p['vehicle']}, {p['vehicle_height_m']:,} m ({round(p['vehicle_height_m'] / 0.3048):,} ft) tall"),
            ('Height source', p['vehicle_height_source']),
            ('Max-Q altitude', f"{p['maxq_altitude_m']:,} m ({round(p['maxq_altitude_m'] / 0.3048):,} ft)"),
            ('First-stage cutoff altitude', f"{p['meco_altitude_m']:,} m ({round(p['meco_altitude_m'] / 0.3048):,} ft)"),
            ('Last-burn cutoff altitude', f"{p['lastburn_altitude_m']:,} m ({round(p['lastburn_altitude_m'] / 0.3048):,} ft)"),
            ('Reference flight', p['flight'])]
    if p.get('flight_note'): rows.append(('Why this flight', p['flight_note']))
    rows.append(('Altitude source', p['source']))
    if p.get('location_source'): rows.append(('Location', p['location_source']))
    if p.get('pad_elevation'): rows.append(('Pad elevation', p['pad_elevation']))
    if p.get('status_source'): rows.append(('Status source', p['status_source']))
    return rows

def table(rows):
    t = ''.join(f'<tr><td><b>{html.escape(a)}</b></td><td>{html.escape(str(b))}</td></tr>' for a, b in rows)
    return f'<![CDATA[<table>{t}</table>]]>'

def describe(p):
    return table(ring_rows(p))

K = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
     '<name>Where you can see a US launch</name>',
     '<description>Terrain-shaped launch visibility rings. Max-Q area filled; outer line is the high plume '
     '(daytime: first-stage cutoff altitude; twilight: last-burn cutoff altitude). Dashed lines are planned Starship sites.</description>']
styles = set()
def style_id(color, kind, planned):
    sid = f"s{color[1:]}{'q' if kind == 'max-q' else 'p'}{'d' if planned else ''}"
    if sid not in styles:
        styles.add(sid)
        fill = 0.30 if (kind == 'max-q' and not planned) else 0.0
        width = 2.5 if kind == 'max-q' else 4.0
        K.append(f'<Style id="{sid}"><LineStyle><color>{kml_color(color, 1.0)}</color><width>{width}</width></LineStyle>'
                 f'<PolyStyle><color>{kml_color(color, fill)}</color><fill>{1 if fill else 0}</fill><outline>1</outline></PolyStyle></Style>')
    return sid
body = []
for mode in ('day', 'twilight'):
    body.append(f'<Folder><name>{MODE_NAME[mode]}</name><visibility>{1 if mode == "day" else 0}</visibility><open>1</open>')
    by_site = {}
    for f in rings[mode]['features']:
        by_site.setdefault(f['properties']['site'], []).append(f)
    for site, feats in by_site.items():
        vis = 1 if mode == 'day' else 0
        body.append(f'<Folder><name>{html.escape(site)}</name><visibility>{vis}</visibility>')
        for f in feats:
            p = f['properties']; sid = style_id(p['color'], p['kind'], p['planned'])
            name = f"{p['site']}: {p['label']}" + (', planned' if p['planned'] else '')
            body.append(f'<Placemark><name>{html.escape(name)}</name><visibility>{vis}</visibility>'
                        f'<description>{describe(p)}</description><styleUrl>#{sid}</styleUrl>')
            if p['planned']:
                body.append('<MultiGeometry>')
                for poly in polys(f['geometry']):
                    for ring in poly:
                        for d in dashes(ring):
                            body.append(f'<LineString><tessellate>1</tessellate><altitudeMode>clampToGround</altitudeMode>'
                                        f'<coordinates>{coords(d)}</coordinates></LineString>')
                body.append('</MultiGeometry>')
            else:
                body.append('<MultiGeometry>')
                for poly in polys(f['geometry']):
                    body.append('<Polygon><tessellate>1</tessellate><altitudeMode>clampToGround</altitudeMode>'
                                f'<outerBoundaryIs><LinearRing><coordinates>{coords(poly[0])}</coordinates></LinearRing></outerBoundaryIs>')
                    for hole in poly[1:]:
                        body.append(f'<innerBoundaryIs><LinearRing><coordinates>{coords(hole)}</coordinates></LinearRing></innerBoundaryIs>')
                    body.append('</Polygon>')
                body.append('</MultiGeometry>')
            body.append('</Placemark>')
        body.append('</Folder>')
    body.append('</Folder>')
# pins
ICON = 'https://maps.google.com/mapfiles/kml/shapes/placemark_circle.png'
body.append('<Folder><name>Launch sites</name><open>1</open>')
for f in sites['features']:
    p = f['properties']; x, y = f['geometry']['coordinates']
    col = p.get('color_day', '#FFFFFF')
    name = p['name'] + (', planned' if p.get('status') == 'planned' else '') + (f" - {p['note']}" if p.get('note') == 'Suborbital only' else '')
    sid = f"pin{col[1:]}"
    if sid not in styles:
        styles.add(sid)
        K.append(f'<Style id="{sid}"><IconStyle><color>{kml_color(col, 1.0)}</color><scale>1.4</scale><Icon><href>{ICON}</href></Icon></IconStyle>'
                 f'<LabelStyle><scale>1.1</scale></LabelStyle></Style>')
    desc = table(pin_rows(p))
    body.append(f'<Placemark><name>{html.escape(name)}</name><description>{desc}</description><styleUrl>#{sid}</styleUrl>'
                f'<Point><coordinates>{x},{y},0</coordinates></Point></Placemark>')
body.append('</Folder>')
kml = '\n'.join(K + body + ['</Document></kml>'])
with zipfile.ZipFile(f'{OUT}/kml/us-launch-visibility.kmz', 'w', zipfile.ZIP_DEFLATED) as z:
    # fixed timestamp so the same data always gives the same file
    z.writestr(zipfile.ZipInfo('doc.kml', date_time=(1980, 1, 1, 0, 0, 0)), kml, compress_type=zipfile.ZIP_DEFLATED)
print('kmz', len(kml))

# uMap
def umap_feature(f, opts, name, desc):
    g = dict(f); g['properties'] = {'name': name, 'description': desc, '_umap_options': opts}
    return g
layers = []
# uMap shows standard light map tiles, so both layers use the darker daytime colors to stay readable
DAY_COLOR = {f['properties']['site_id']: f['properties']['color'] for f in rings['day']['features']}
for mode in ('day', 'twilight'):
    feats = []
    for f in rings[mode]['features']:
        p = f['properties']
        o = {'color': DAY_COLOR[p['site_id']], 'weight': 2 if p['kind'] == 'max-q' else 3, 'opacity': 1,
             'fill': p['kind'] == 'max-q' and not p['planned'], 'fillColor': DAY_COLOR[p['site_id']], 'fillOpacity': 0.3}
        if p['planned']: o['dashArray'] = '8,6'
        d = '\n'.join(f'**{a}:** {b}' for a, b in ring_rows(p))
        feats.append(umap_feature(f, o, f"{p['site']}: {p['label']}" + (', planned' if p['planned'] else ''), d))
    layers.append({'type': 'FeatureCollection', 'features': feats,
                   '_umap_options': {'name': f'{MODE_NAME[mode]} rings', 'displayOnLoad': mode == 'day', 'browsable': True}})
pins = []
for f in sites['features']:
    p = f['properties']
    nm = p['name'] + (', planned' if p.get('status') == 'planned' else '') + (' - Suborbital only' if p.get('note') == 'Suborbital only' else '')
    d = '\n'.join(f'**{a}:** {b}' for a, b in pin_rows(p))
    pins.append(umap_feature(f, {'color': p.get('color_day', '#555555'), 'iconClass': 'Circle', 'showLabel': True}, nm, d))
layers.append({'type': 'FeatureCollection', 'features': pins, '_umap_options': {'name': 'Launch sites', 'displayOnLoad': True}})
cf = [umap_feature(f, {'color': '#6B5B45', 'weight': 1, 'opacity': 0.6}, f['properties']['label'], 'Elevation contour (USGS)')
      for f in contours['features']]
layers.append({'type': 'FeatureCollection', 'features': cf, '_umap_options': {'name': 'Contours, every 1,000 m', 'displayOnLoad': False}})
umap = {'type': 'umap', 'uri': '', 'properties': {'name': 'Where you can see a US launch', 'zoom': 4, 'easing': False,
        'description': 'Terrain-shaped launch visibility rings from webcast altitudes. Dashed lines are planned Starship sites.'},
        'geometry': {'type': 'Point', 'coordinates': [-96.0, 37.5]}, 'layers': layers}
json.dump(umap, open(f'{D}/us-launch-visibility.umap', 'w'), separators=(',', ':'))
print('umap layers', len(layers))
