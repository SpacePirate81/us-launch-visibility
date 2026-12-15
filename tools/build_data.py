# Build every data file for the web map, uMap and Google Earth from the same ring shapes.
import sys, json, pickle, math
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from export_shapes import ring_polygon
from sites import horizon_km

OUT = sys.argv[1]
MI = 1.609344; FT = 0.3048
DAY = {'vandenberg': '#1E8C74', 'starbase': '#7E57B5', 'cape-canaveral': '#D2691E', 'wallops': '#B83A4B'}
TW = {'vandenberg': '#34C3A0', 'starbase': '#A884E8', 'cape-canaveral': '#F28C3A', 'wallops': '#EE5E73'}
F15 = dict(flight='Starship Flight 15, Nov 13, 2026, Pad 2, Starbase, Texas',
           source='SpaceX webcast telemetry (spacex.com/launches/starship-flight-15)',
           maxq=(7500, 'Max-Q', 'T+0:58'), meco=(55900, 'Booster engine cutoff (MECO)', 'T+2:19'),
           lastburn=(162000, 'Ship engine cutoff', 'T+8:09'))
SITES = [
 dict(id='vandenberg', name='Vandenberg', location_source='Rounded map point near the launch complexes, not a surveyed pad position', lat=34.73, lon=-120.57, status='active', vehicle='Falcon 9', vehicle_height_m=70,
      pkl='viewshed.pkl', key='Vandenberg', flight='OneWeb 21, Dec 7, 2026, SLC-4E',
      source='SpaceX webcast telemetry (spacex.com/launches)', maxq=(9800, 'Max-Q', 'T+1:05'), meco=(55100, 'Main engine cutoff (MECO)', 'T+2:12'),
      lastburn=(178000, 'Second-stage engine cutoff (SECO-1)', 'T+8:08')),
 dict(id='starbase', name='Starbase', location_source='Rounded map point near the launch complexes, not a surveyed pad position', lat=26.0, lon=-97.16, status='active', vehicle='Starship', vehicle_height_m=124,
      pkl='viewshed.pkl', key='Starbase', **F15),
 dict(id='cape-canaveral', name='Cape Canaveral', location_source='Rounded map point near the launch complexes, not a surveyed pad position', lat=28.5, lon=-80.6, status='active', vehicle='Falcon 9', vehicle_height_m=70,
      pkl='viewshed.pkl', key='Cape Canaveral', flight='MDA CHORUS, Dec 4, 2026, SLC-40',
      source='SpaceX webcast telemetry (spacex.com/launches/mdachorus)', maxq=(10600, 'Max-Q', 'T+1:08'), meco=(55100, 'Main engine cutoff (MECO)', 'T+2:15'),
      lastburn=(167000, 'Second-stage engine cutoff (SECO-1)', 'T+7:57')),
 dict(id='wallops', name='Wallops', location_source='Rounded map point near the launch complexes, not a surveyed pad position', lat=37.84, lon=-75.48, status='active', vehicle='Electron', vehicle_height_m=18,
      pkl='viewshed.pkl', key='Wallops', flight='Night Owls Never Sleep, Nov 27, 2026 (NZDT), Launch Complex 1, New Zealand',
      source='Rocket Lab webcast telemetry and mission control callouts', maxq=(11000, 'Max-Q', 'T+1:09'), meco=(66000, 'Main engine cutoff (MECO)', 'T+2:32'),
      lastburn=(189000, 'Second-stage engine cutoff', 'about T+9:02'),
      flight_note='Latest orbital Electron flight; recent Wallops Launch Complex 2 flights are suborbital'),
 dict(id='lc39a-starship', name='LC-39A Starship', ring_color='cape-canaveral', lat=28.6079, lon=-80.6038, status='planned',
      vehicle='Starship', vehicle_height_m=124, pkl='viewshed_ksc.pkl', key='LC-39A Starship',
      location_source='NASA HAER FL-8-11-F, UTM zone 17, 538713 E, 3164403 N (datum not stated; read as NAD27)',
      pad_elevation='48 ft (NASA HAER FL-8-11-F); 20 ft (USGS 100 m elevation grid)',
      status_source='FAA Record of Decision for Starship at LC-39A, Jan 2026', **F15),
 dict(id='starbase-louisiana', name='Starbase, Louisiana', ring_color='starbase', lat=29.6466076, lon=-92.4531922, status='planned',
      vehicle='Starship', vehicle_height_m=124, pkl='viewshed_la.pkl', key='Pecan Island Starship',
      location_source='USGS GNIS 543568, Pecan Island populated place, Vermilion Parish (pad coordinates not found)',
      pad_elevation='3 m (10 ft) (USGS 100 m elevation grid at the Pecan Island point)',
      status_source='Louisiana Economic Development release, Aug 25, 2026: construction 2027, first launch as soon as 2029', **F15),
]
PINS = [
 dict(id='spaceport-america', name='Spaceport America', note='Suborbital only', lat=32.99, lon=-106.97, status='suborbital'),
 dict(id='kodiak', name='Kodiak, Alaska', note='Pacific Spaceport Complex', lat=57.43, lon=-152.34, status='no-rings'),
]
HEIGHT_SOURCE = {'Falcon 9': 'spacex.com/vehicles/falcon-9', 'Starship': 'spacex.com/vehicles/starship',
                 'Electron': 'rocketlabcorp.com/launch/electron'}
MODES = {'day': ('meco', 'High plume only'), 'twilight': ('lastburn', 'High plume only')}

def r1(x): return round(x, 1)
cache = {}
rings = {m: [] for m in MODES}
for s in SITES:
    if s['pkl'] not in cache:
        with open(s['pkl'], 'rb') as fh:
            cache[s['pkl']] = pickle.load(fh)
    vs = cache[s['pkl']]
    cid = s.get('ring_color', s['id'])
    for mode, (okey, olabel) in MODES.items():
        feats = []
        for kind, key, label in (('high-plume', okey, olabel), ('max-q', 'maxq', 'Visible near max-Q')):
            H, event, t = s[key]
            vkey = 'cutoff' if key == 'meco' else key
            geom, rmin, rmax = ring_polygon(vs[(s['key'], vkey)], H, s['lat'], s['lon'])
            feats.append({'type': 'Feature', 'geometry': geom, 'properties': {
                'site_id': s['id'], 'site': s['name'], 'mode': mode, 'kind': kind, 'label': label,
                'status': s['status'], 'planned': s['status'] == 'planned', 'vehicle': s['vehicle'],
                'event': event, 'event_time': t, 'altitude_m': H, 'altitude_ft': round(H / FT),
                'reference_flight': s['flight'], 'altitude_source': s['source'],
                **({'flight_note': s['flight_note']} if 'flight_note' in s else {}),
                'plain_horizon_mi': r1(horizon_km(H) / MI),
                'reach_min_mi': r1(rmin / MI), 'reach_max_mi': r1(rmax / MI),
                'color': (DAY if mode == 'day' else TW)[cid]}})
            print(s['id'], mode, kind, geom['type'], f"{rmin:.0f}-{rmax:.0f} km", flush=True)
        rings[mode] += feats
def fc(feats, **meta): return {'type': 'FeatureCollection', **meta, 'features': feats}
meta = {'name': None}
for mode in MODES:
    json.dump(fc(rings[mode], name=f'us-launch-visibility-{mode}'), open(f'{OUT}/data/rings-{mode}.geojson', 'w'), separators=(',', ':'))
site_feats = []
for s in SITES:
    p = {k: v for k, v in s.items() if k not in ('pkl', 'key', 'lat', 'lon', 'ring_color', 'maxq', 'meco', 'lastburn')}
    cid = s.get('ring_color', s['id'])
    p.update(vehicle_height_source=HEIGHT_SOURCE[s['vehicle']], color_day=DAY[cid], color_twilight=TW[cid],
             maxq_altitude_m=s['maxq'][0], meco_altitude_m=s['meco'][0], lastburn_altitude_m=s['lastburn'][0])
    site_feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [s['lon'], s['lat']]}, 'properties': p})
for p in PINS:
    site_feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [p['lon'], p['lat']]},
                       'properties': {k: v for k, v in p.items() if k not in ('lat', 'lon')}})
json.dump(fc(site_feats, name='us-launch-sites'), open(f'{OUT}/data/sites.geojson', 'w'), indent=1)
